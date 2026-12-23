# Current State

Snapshot from **2026-12-23**, branch `chore/agent-planning-setup` at `563b716`. Update this file whenever the focus changes or a blocker is resolved.

## Focus

[Phase 1](ROADMAP.md): get back to a working baseline, then finish the ingestion command.

**In short:** the cleaner, chunker, and chat route exist, but the latest commit left ingestion and retrieval broken partway through a refactor.

## Blockers

### 1. Retrieval and ingestion use a column that no longer exists

`563b716` removed `document_name` from the `Chunks` model, but three places still rely on it:

- `list_document_names` and `retrieve_sources` in [search.py](../backend/services/search.py)
- `Chunks(... document_name=...)` in [ingest.py](../backend/services/ingest.py)
- The `Source` schema, which fills `document_name` from the chunk

Every valid chat request reaches `list_document_names` first, so it fails with a 502. The chat tests replace these functions with fakes, so they do not catch it.

**Decision needed:** join to `documents` (one copy of the name, recommended) or restore the column (simpler queries, duplicated data).

A database created before this change still has `document_name` as a required column, so new inserts will fail there until it is changed or reset.

### 2. `ingest.py` cannot be imported

Everything under `if __name__ == "__main__":` is commented out, which is an `IndentationError`. Behind that:

- `ingest_docs` stops after chunking. It never embeds, stores, or returns a count.
- `ingest_documents` has the storage logic but calls `load_documents`, which is commented out.
- `load_document` treats the result of `get_filings()` as one filing. It is a collection, with no `.markdown()` or `.period_of_report`; one filing must be selected first.
- `load_document` calls `company.latest()` without its required `form` argument. Metadata should come from the selected filing anyway.

### 3. The dev container does not set itself up

- It runs `uv sync --frozen`, but there is no `pyproject.toml` or `uv.lock`.
- The database image is `postgres:latest`, which does not include pgvector, so `CREATE EXTENSION vector` will fail.
- `.python-version` says 3.14 while the Dockerfile uses a 3.15 image.
- `.venv` does not have pytest installed.

## Tests

Default `pytest` run on Python 3.14 with `requirements-dev.txt`, in a clean environment with placeholder credentials: **118 passed, 13 failed, 1 file failed to load.**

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
- **`GET /docs` is unprotected.** It returns the full text of every filing with no rate limit.
- **Invalid escape warning** in `chunk.py`: `TABLE_SEPARATOR_RE` needs a raw string.
- **Dead code:** the old `chunk_doc`, commented-out functions, and a `retry` helper that no service uses.

## Next steps

1. Decide where the document name lives, then fix blocker 1 and add a test that runs against a real schema.
2. Decide on uv or requirements files, then fix the dev container.
3. Settle the design of the ingestion command, then merge `ingest_docs` and `ingest_documents` into one flow.
4. Work through the failing tests.
5. Fix the chat history bug.

## Uncommitted work

`requirements.txt` was cut down to direct dependencies. `requirements-dev.txt`, `.python-version`, `.devcontainer/`, `.claude/`, and these planning documents are new.

`main` already contains the cleaner and chunker work from 2026-12-14. This branch adds one commit, `563b716`, and lacks some README edits made on `main`.
