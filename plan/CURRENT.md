# Current State

Snapshot from **2026-12-23**, branch `feat/10_k_integration`. Blockers 1 and 2, and the test results were updated on **2026-12-28**; the rest is older. Update this file whenever the focus changes or a blocker is resolved.

## Focus

Planning and setup are finished and merged into this branch. **Next up** is [Phase 1A and 1B](ROADMAP.md): repair, then ingestion.

**In short:** the cleaner, chunker, and chat route exist, but `563b716` left ingestion and retrieval broken partway through a refactor. Retrieval is now fixed, but has not run against a real database. Ingestion works only from files in `docs/`.

## Blockers

### 1. Retrieval used a column that no longer exists (resolved 2026-12-28)

`563b716` removed `document_name` from the `Chunks` model. Search, ingestion, and the `Source` schema now take the name from the `documents` table. [test_search.py](../backend/tests/test_search.py) runs the real search functions with a fake session.

**Still open:** a database created before this change has `document_name` as a required column on `document_chunks`, so new inserts will fail there until it is changed or reset.

### 2. Ingestion only reads local files

[ingest.py](../backend/services/ingest.py) cleans, chunks, embeds, and stores every `.md` file in `docs/`. Each one needs a `.json` file with the same name holding its filing details, checked by hand; a missing or invalid file stops the run. Re-running refreshes the details of an unchanged filing without embedding it again.

Fetching from SEC (`load_document`, `ingest_docs`) is commented out and unfinished, and `--year` and `--ticker` are ignored. `get_filings()` returns a collection, so one filing must be selected first, and metadata should come from that filing rather than `company.latest()`.

**Decided for when it is finished:** `--year` is the calendar year the filing was made, the stored link is `.filing_url` (the report itself), and there is no `documents.txt` list.

### 3. No local database with pgvector yet

- **The container still runs the old image.** `docker-compose.yml` names `pgvector/pgvector:0.8.7-pg18-trixie`, but it has not been rebuilt, so `CREATE EXTENSION vector` fails. The old database had no tables, so there is nothing to migrate.
- **`EXTERNAL_URL` in `.env` points at the production database on Render.** Starting the app creates any missing tables there, and ingestion would write there.

**Do not start the app or run ingestion until both are changed.** The rebuild is next. The local address is `postgresql://postgres:postgres@localhost:5432/postgres`.

The default `pytest` run does not touch the database, so it is safe before then. It does call the real Gemini API once if `.env` has a key (`test_embeds`).

## Tests

`pytest` on Python 3.14, without `test_sandbox.py`: **155 passed, 7 failed, 1 skipped.** The 6 `live` tests are deselected by default.

| Failing | Count | Cause |
|---|---|---|
| `test_chunk_golden.py`, cases 02-06 and 08 | 6 | Known; being handled with the chunker work |
| `test_ingest_cli.py::test_load_documents_valid` | 1 | Passes a year and ticker to `load_documents()`, which takes no arguments |

`test_sandbox.py::test_embeds` was not run: it calls the real Gemini API but is not marked `live`.

## Smaller issues

- **`GET /docs` is unprotected.** It has no rate limit. It now returns only names, tickers, and SEC links, not the filings' text.
- **Invalid escape warning** in `chunk.py`: `TABLE_SEPARATOR_RE` needs a raw string.
- **Dead code:** the old `chunk_doc`, commented-out functions, and a `retry` helper that no service uses.

## Decided, not built yet

- **Starter questions:** 5-10 per filing, stored in `documents.metadata` and checked by hand. The page shows a random few until the user's first message, then none.
- **Later:** make the question suggested at the end of an answer clickable.

## Next steps

1. Rebuild the dev container, point `EXTERNAL_URL` at the local database, and confirm `CREATE EXTENSION vector` works.
2. Run `ingest_documents` for real against the local database, and add a test that uses a real schema.
3. Settle the open decisions for the Gemini summary and starter questions in the [roadmap](ROADMAP.md#open-decisions).
4. Work through the remaining failing tests.

## Branches

`main` already contains the cleaner and chunker work from 2026-12-14. This branch adds the unfinished ingestion change (`563b716`) plus the planning and setup work, and lacks some README edits made on `main`.

**Nothing goes to `main` for now**, including the planning files. Merging would mean reconfiguring Render, which waits until the system is stable (Phase 2). Until then, work lands on `feat/10_k_integration`.
