import os
import sys
import pytest
import subprocess
import argparse

from pathlib import Path

from backend.services import ingest

from edgar import CompanyNotFoundError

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

@pytest.mark.parametrize("existing", [
    None,
    ingest.Documents(document_name="COST.md", content="old", metadata_={"fingerprint": "old", "ticker": "COST"}),
], ids=["new", "changed"])
def test_ingest_stores_document_name_in_metadata(existing, monkeypatch):
    monkeypatch.setattr(ingest, "load_documents", lambda: [{"filename": "COST.md", "text": "# PART I\n\nSome text."}])
    monkeypatch.setattr(ingest, "embed_chunks", lambda chunks: [[0.0]] * len(chunks))
    had_ticker = existing is not None
    db = _FakeSession(existing)

    count = ingest.ingest_documents(db)

    metadata = db.document.metadata_
    assert count == len(db.document.chunks) == 1
    assert metadata["document_name"] == "COST.md"
    assert metadata["fingerprint"] != "old"
    assert ("ticker" in metadata) == had_ticker  # existing metadata is kept
