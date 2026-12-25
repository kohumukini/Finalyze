# Current State

Snapshot from **2026-12-23**, branch `feat/10_k_integration`. Application code is unchanged since `563b716`. Update this file whenever the focus changes or a blocker is resolved.

## Focus

Planning and setup are finished and merged into this branch. **Next up** is [Phase 1A and 1B](ROADMAP.md): repair, then ingestion.

**In short:** the cleaner, chunker, and chat route exist, but `563b716` left ingestion and retrieval broken partway through a refactor.

## Blockers

### 1. Retrieval and ingestion use a column that no longer exists

`563b716` removed `document_name` from the `Chunks` model, but three places still rely on it:

- `list_document_names` and `retrieve_sources` in [search.py](../backend/services/search.py)
- `Chunks(... document_name=...)` in [ingest.py](../backend/services/ingest.py)
- The `Source` schema, which fills `document_name` from the chunk

Every valid chat request reaches `list_document_names` first, so it fails with a 502. The chat tests replace these functions with fakes, so they do not catch it.

**Decided:** take the name from the `documents` table, so there is one copy of it. Not implemented yet. Once each chat covers one filing (Phase 1C), that filing is already loaded and its name comes with it.

A database created before this change still has `document_name` as a required column, so new inserts will fail there until it is changed or reset.

### 2. `ingest.py` cannot be imported

Everything under `if __name__ == "__main__":` is commented out, which is an `IndentationError`. Behind that:

- `ingest_docs` stops after chunking. It never embeds, stores, or returns a count.
- `ingest_documents` has the storage logic but calls `load_documents`, which is commented out.
- `load_document` treats the result of `get_filings()` as one filing. It is a collection, with no `.markdown()` or `.period_of_report`; one filing must be selected first.
- `load_document` calls `company.latest()` without its required `form` argument. Metadata should come from the selected filing anyway.

### 3. No local database with pgvector yet

- **The container still runs the old image.** `docker-compose.yml` names `pgvector/pgvector:0.8.7-pg18-trixie`, but it has not been rebuilt, so `CREATE EXTENSION vector` fails. The old database had no tables, so there is nothing to migrate.
- **`EXTERNAL_URL` in `.env` points at the production database on Render.** Starting the app creates any missing tables there, and ingestion would write there.

**Do not start the app or run ingestion until both are changed.** The rebuild is deliberately waiting for the ingestion code. The local address is `postgresql://postgres:postgres@localhost:5432/postgres`.

The default `pytest` run does not touch the database, so it is safe before then. It does call the real Gemini API once if `.env` has a key (`test_embeds`).

## Tests

`uv run pytest` on Python 3.14, with placeholder credentials: **118 passed, 13 failed, 1 file failed to load.**

| Failing | Count | Cause |
|---|---|---|
| `test_chunk_golden.py` | 8 | Tests the old `chunk_doc`, not the `chunk_document` used by ingestion |
| `test_chunk.py::test_chunk_overlap` | 3 | Expects exactly 100 shared characters; the chunker snaps to word boundaries, and some neighbouring chunks share none |
| `golden_master_test.py`, case 06 | 1 | The cleaner does not rejoin a sentence split around a number |
| `test_sandbox.py::test_embeds` | 1 | Calls the real Gemini API but is not marked `live`; it failed on the placeholder key |
| `test_ingest_cli.py` | Not loaded | Blocker 2. It also calls `load_documents`, while the code now has `load_document` |

For the first three rows, decide whether the code or the expectation is wrong before changing either.

## Smaller issues

- **Chat history loses the user's question.** [chat.js](../frontend/chat.js) stores the literal text `'message'` instead of the variable, so follow-up questions lack context.
- **`GET /docs` is unprotected.** It returns the full text of every filing with no rate limit. Phase 1C reduces it to a list of names.
- **Invalid escape warning** in `chunk.py`: `TABLE_SEPARATOR_RE` needs a raw string.
- **Dead code:** the old `chunk_doc`, commented-out functions, and a `retry` helper that no service uses.

## Next steps

1. Fix blocker 1.
2. Settle the open decisions for 1B in the [roadmap](ROADMAP.md#open-decisions), since they shape what ingestion stores.
3. Merge `ingest_docs` and `ingest_documents` into one flow, with offline tests.
4. Rebuild the dev container, point `EXTERNAL_URL` at the local database, and confirm `CREATE EXTENSION vector` works.
5. Run ingestion for real against the local database, and add a test that uses a real schema.
6. Work through the remaining failing tests, and fix the chat history bug.

## Branches

`main` already contains the cleaner and chunker work from 2026-12-14. This branch adds the unfinished ingestion change (`563b716`) plus the planning and setup work, and lacks some README edits made on `main`.

**Nothing goes to `main` for now**, including the planning files. Merging would mean reconfiguring Render, which waits until the system is stable (Phase 2). Until then, work lands on `feat/10_k_integration`.
