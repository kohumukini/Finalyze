"""Runs the real search functions, which test_chat.py replaces with fakes. No database needed."""
from sqlalchemy.dialects import postgresql

from backend.core.config import EMBEDDING_DIMENSIONS
from backend.core.database import Chunks, Documents
from backend.services import search


class _FakeSession:
    """Returns canned rows, and compiles each statement so an invalid one still fails."""

    def __init__(self, rows):
        self.rows = rows
        self.statements = []

    def execute(self, statement):
        self.statements.append(str(statement.compile(dialect=postgresql.dialect())))
        return self

    def all(self):
        return self.rows


def test_list_catalog_keeps_fingerprint_and_link_from_the_model():
    details = {"company": "Costco", "ticker": "COST", "period_of_report": "2026-08-30", "filing_date": "2026-10-07"}
    db = _FakeSession([
        ("COST.md", {**details, "document_name": "COST.md", "fingerprint": "f" * 64, "filing_url": "https://www.sec.gov/x"}),
        ("KO.md", {"fingerprint": "f" * 64}),  # stored before the details were
    ])

    assert [e.model_dump(mode="json", exclude_none=True) for e in search.list_catalog(db)] == [
        {"document_name": "COST.md", **details},
        {"document_name": "KO.md"},
    ]
    assert db.statements == ["SELECT documents.document_name, documents.metadata \nFROM documents"]


def test_retrieve_sources_takes_name_from_document(monkeypatch):
    monkeypatch.setattr(search, "embed_chunks", lambda texts: [[0.0] * EMBEDDING_DIMENSIONS] * len(texts))
    document = Documents(document_name="COST.md")
    near = Chunks(chunk_id=27, content="Net sales rose.", document=document)
    far = Chunks(chunk_id=28, content="Unrelated.", document=document)
    db = _FakeSession([(near, 0.1), (far, search.MAX_DISTANCE + 0.1)])

    sources = search.retrieve_sources(["sales", "revenue"], db)

    assert [s.model_dump() for s in sources] == [
        {"id": 27, "document_name": "COST.md", "section": None, "excerpt": "Net sales rose."}
    ]
