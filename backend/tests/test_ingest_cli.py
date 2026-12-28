import argparse
from pathlib import Path

import pytest
from edgar import CompanyNotFoundError

from backend.services import ingest

target_dir = Path(__file__).resolve().parents[2]

class _FakeFiling:
    accession_no = "0000909832-26-000093"
    filing_date = "2026-10-15"
    period_of_report = "2026-08-30"

    def markdown(self) -> str:
        return "# Item 1. Business\nSample 10-K markdown."
    
class _FakeCompany: 
    def __init__(self, ticker) -> None: 
        self.ticker = ticker
        self.cik = "0000909832"
    
    def get_filings(self, form: str = "10-K"):
        return self
    
    def latest(self): 
        return _FakeFiling()

@pytest.mark.parametrize("argv, year, ticker", [
    (["--year", "2025", "--ticker", "AAPL"], 2025, "AAPL"),  # both given
    (["--year=2023", "--ticker=TMUS"], 2023, "TMUS"),         # --flag=value form
])
def test_arg_valid(argv, year, ticker):
    result = ingest._parse_args(argv)

    assert isinstance(result, argparse.Namespace)
    assert result.year == year
    assert result.ticker == ticker

@pytest.mark.parametrize("argv", [
    ["2026", "ticker"],                    # positional values, no flags
    ["--year", ""],                        # empty year
    ["--year", "abc"],                     # year is not an integer
    ["--year", "2025.5"],                  # year is not a whole number
    ["--year"],                            # flag without a value
    ["--ticker"],                          # flag without a value
    ["--tickers", "AAPL"],                 # unknown flag
    ["--ticker", "COST"],                  # year is required
    ["--year", "2024"],                    # ticker is required                                    # both are required
])
def test_arg_invalid(argv): 
    with pytest.raises(SystemExit) as exc_info: 
        ingest._parse_args(argv)
        
    assert exc_info.value.code == 2

@pytest.mark.live
@pytest.mark.parametrize("argv", [
    ["--year", "1999", "--ticker", "APPL"],
    ["--year", "2000", "--ticker", "asdf"],
    ["--year", "1", "--ticker", "APPL"],
    ["--year", "2027", "--ticker", "1"],
    ["--year", "0", "--ticker", "asdf"],
    ["--year", "1999", "--ticker", "`"],
])
def test_invalid_year_or_ticker(argv): 
    with pytest.raises((ValueError ,CompanyNotFoundError)):
        arguments = ingest._parse_args(argv)
        result = ingest.load_documents(arguments.year, arguments.ticker)
    
@pytest.mark.parametrize(
    ("argv", "expected"), 
    [
        (
            ["--year", "2026", "--ticker", "COST"],
            {
                "filename": "COST_10-K_fiscal_year_ended_2026-08-30.md",
                "metadata": {
                    "ticker": "COST",
                    "cik": "0000909832",
                    "filing_date": "2026-10-15",
                    "period_of_report": "2026-08-30",
                    "accession_no": "0000909832-26-000093"
                }
            }
        )
    ]
)
def test_load_documents_valid(argv, expected, monkeypatch, tmp_path): 
    monkeypatch.setattr(ingest, "Company", lambda ticker: _FakeCompany(ticker))
    monkeypatch.setattr(ingest, "DOCS_DIR", tmp_path)
    
    parsed = ingest._parse_args(argv)
    records = ingest.load_documents(parsed.year, parsed.ticker)
    
    print(expected)
    
    assert len(records) == 2
    assert expected["filename"] == records["filename"]
    assert expected["metadata"].items() <= records["metadata"].items()

class _FakeSession:
    def __init__(self, existing=None):
        self.document = existing

    def execute(self, statement):
        return self

    def scalar_one_or_none(self):
        return self.document

    def add(self, document):
        self.document = document

    def commit(self):
        pass

FILING = {
    "filename": "COST.md",
    "text": "# PART I\n\nSome text.",
    "metadata": {
        "company": "Costco",
        "ticker": "COST",
        "period_of_report": "2026-08-30",
        "filing_date": "2026-10-07",
        "filing_url": "https://www.sec.gov/cost.htm",
    },
}

@pytest.mark.parametrize("existing", [
    None,
    ingest.Documents(document_name="COST.md", content="old", metadata_={"fingerprint": "old", "summary": "kept"}),
], ids=["new", "changed"])
def test_ingest_stores_document_name_in_metadata(existing, monkeypatch):
    monkeypatch.setattr(ingest, "load_documents", lambda: [FILING])
    monkeypatch.setattr(ingest, "embed_chunks", lambda chunks: [[0.0]] * len(chunks))
    had_summary = existing is not None
    db = _FakeSession(existing)

    count = ingest.ingest_documents(db)

    metadata = db.document.metadata_
    assert count == len(db.document.chunks) == 1
    assert metadata["document_name"] == "COST.md"
    assert metadata["fingerprint"] != "old"
    assert FILING["metadata"].items() <= metadata.items()
    assert ("summary" in metadata) == had_summary  # existing metadata is kept

def test_ingest_unchanged_refreshes_metadata_without_embedding(monkeypatch):
    monkeypatch.setattr(ingest, "load_documents", lambda: [FILING])
    monkeypatch.setattr(ingest, "embed_chunks", lambda chunks: [[0.0]] * len(chunks))
    db = _FakeSession()
    ingest.ingest_documents(db)
    chunks = list(db.document.chunks)
    # Like a row stored before the filing details were
    db.document.metadata_ = {"fingerprint": db.document.metadata_["fingerprint"]}

    def fail(_):
        raise AssertionError("embedded an unchanged filing")
    monkeypatch.setattr(ingest, "embed_chunks", fail)

    assert ingest.ingest_documents(db) == 0
    assert db.document.chunks == chunks
    assert FILING["metadata"].items() <= db.document.metadata_.items()

def test_docs_have_valid_filing_details():
    for document in ingest.load_documents():
        outline = ingest._extract_outline(ingest.clean_markdown(document["text"]))
        ingest.DocumentMetadata(
            **document["metadata"], document_name=document["filename"], fingerprint="0" * 64, outline=outline
        )
        assert [p.part for p in outline] == ["PART I", "PART II", "PART III", "PART IV"]

def test_extract_outline():
    text = "# PART I\n\n### Item 1—Business\n\nSee Item 7.\n\n### Other\n\n### Item 1A—Risk Factors\n\n# PART II\n\n### Item 5—Market"

    assert [p.model_dump() for p in ingest._extract_outline(text)] == [
        {"part": "PART I", "item_count": 2, "items": ["Item 1—Business", "Item 1A—Risk Factors"]},
        {"part": "PART II", "item_count": 1, "items": ["Item 5—Market"]},
    ]
