import os
import sys
import json
import hashlib
import argparse

from pathlib import Path
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from edgar import set_identity, use_local_storage
from edgar import Company, CompanyNotFoundError

from ..core.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL
from ..core.database import Chunks, Documents, SessionLocal, init_db
from ..core.logger import configure_logging, get_logger
from .embed import embed_chunks
from .chunk import chunk_document, clean_markdown

IDENTITY_FIRST = os.getenv("IDENTITY_FIRST")
IDENTITY_LAST = os.getenv("IDENTITY_LAST")
IDENTITY_EMAIL = os.getenv("IDENTITY_EMAIL")

set_identity(f"{IDENTITY_FIRST} {IDENTITY_LAST} {IDENTITY_EMAIL}")

logger = get_logger(__name__)
DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"

def _document_fingerprint(chunks: list[str], embedding_model: str, chunk_dimensions: int) -> str:
    payload = json.dumps([chunks, embedding_model, chunk_dimensions])
    return hashlib.sha256(payload.encode()).hexdigest()

# def load_documents(): 
#     documents = []
#     for filename in sorted(os.listdir(DOCS_DIR)):
#         if filename.endswith(".md"): 
#             filepath = DOCS_DIR / filename
#             with open(filepath, "r", encoding="utf-8") as f:
#                 text = f.read()
#             documents.append({
#                 "filename": filename, 
#                 "text": text
#             })
            
    # logger.info("Loaded %d document(s)", len(documents))
    # return documents
    
def _parse_args(argv: list[str]) -> argparse.Namespace: 
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, dest="year", required=True)
    parser.add_argument("--ticker", type=str, dest="ticker", required=True)
    return parser.parse_args(argv)

def load_document(year: int, ticker: str) -> dict:
    if not 2000 <= year <= datetime.now().year:
        raise ValueError(f"Invalid year: {year}. Must be between 2000 and the current year.")
    
    try: 
        company = Company(ticker)
    except CompanyNotFoundError: 
        raise
    
    filing = company.get_filings(form="10-K", amendments=False, year=year)
    if not filing: 
        raise LookupError(f"[Filing Retrieval] No document found in {year} for {ticker}")
    
    full_text = filing.markdown()
    
    document = {
        "filename": f"{ticker.upper}_10-K_fiscal_year_ended_{filing.period_of_report}.md",
        "content": full_text, 
        "metadata": {
            "ticker": ticker,
            "cik": company.cik, 
            "filing_date": str(company.latest().filing_date), 
            "period_of_report": (company.latest().report_date), 
            "accession_no": company.latest().accession_no
        }
    }
    
    return document

def ingest_docs(db: Session) -> int:
    """Download text documents locally, and store the documents, chunks, and embeddings within the database"""
    ingest_chunks = 0
    args = _parse_args(sys.argv[1:])
    
    document = load_document(args.year, args.ticker)
    text = document['content']
    
    chunks = [c for c in chunk_document(clean_markdown(text)) if c]
    if not chunks: 
        raise ValueError("[Ingestion - Chunk] Chunking produced an empty list")

def ingest_documents(db: Session) -> int:
    """Replace the database copy of local text documents and their embeddings."""
    ingested_chunks = 0
    for document_data in load_documents():
        text = document_data['text']
        chunks = [c for c in chunk_document(clean_markdown(text)) if c]
        
        if not chunks: 
            raise ValueError("Chunking produced an empty list; document may be blank or unreadable")
        
        document = db.execute(
            select(Documents).where(
                Documents.document_name == document_data["filename"],
            )
        ).scalar_one_or_none()
        
        current_hash = _document_fingerprint(chunks, EMBEDDING_MODEL, EMBEDDING_DIMENSIONS)
        
        if document and current_hash == document.metadata_.get("fingerprint"): 
            continue
        
        if document: 
            document.content = document_data["text"]
            document.metadata_ = {**(document.metadata_ or {}), "fingerprint": current_hash}
            document.chunks.clear()
        else:
            document = Documents(
                content=document_data["text"],
                document_name = document_data["filename"],
                metadata_ = { "fingerprint": current_hash }
            )
            db.add(document)
            
            

        embeddings = embed_chunks(chunks)
        document.chunks.extend(
            Chunks(content=content, embedding=embedding, document_name=document_data["filename"])
            for content, embedding in zip(chunks, embeddings)
        )
        ingested_chunks += len(chunks)

        db.commit()
    return ingested_chunks

if __name__ == "__main__":
    # configure_logging()
    # init_db()
    # with SessionLocal() as db:
    #     logger.info("Ingested %d chunk(s)", ingest_documents(db))
