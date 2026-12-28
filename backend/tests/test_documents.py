from datetime import datetime
from types import SimpleNamespace

from sqlalchemy.dialects import postgresql

from backend.app import app
from backend.core.database import get_db_session

URL = "https://www.sec.gov/Archives/edgar/data/909832/000090983226000093/cost-20260830.htm"


class _FakeSession:
    def execute(self, statement):
        self.sql = str(statement.compile(dialect=postgresql.dialect()))
        return self

    def all(self):
        row = {"timestamp": datetime(2026, 12, 28)}
        return [
            SimpleNamespace(
                document_id=1, document_name="COST.md", **row,
                metadata_={"ticker": "COST", "filing_url": URL, "fingerprint": "f" * 64},
            ),
            SimpleNamespace(document_id=2, document_name="KO.md", **row, metadata_={"fingerprint": "f" * 64}),
        ]


def test_docs_returns_link_without_text_or_fingerprint(client):
    db = _FakeSession()
    app.dependency_overrides[get_db_session] = lambda: db

    response = client.get("/docs")

    assert response.status_code == 200
    base = {"timestamp": "2026-12-28T00:00:00"}
    assert response.json() == [
        {"document_id": 1, "document_name": "COST.md", **base, "ticker": "COST", "filing_url": URL},
        {"document_id": 2, "document_name": "KO.md", **base, "ticker": None, "filing_url": None},
    ]
    assert "documents.content" not in db.sql
