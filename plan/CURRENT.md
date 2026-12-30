# Current State

Updated **2026-12-30**. Only what matters right now: delete anything resolved. Later work belongs in [ROADMAP.md](ROADMAP.md).

## Focus

**Validate the existing code. No new features.** Read through each part, confirm it does what [ARCHITECTURE.md](ARCHITECTURE.md) says, and check that its tests would catch it breaking. Start with the chunker.

## Watch out

- **`EXTERNAL_URL` in `.env` points at the production database** unless you have changed it. Starting the app creates missing tables there, and `python -m backend.services.ingest` writes there. The local address is `postgresql://postgres:postgres@localhost:5432/postgres`, and needs the dev container rebuilt for pgvector.
- **`test_sandbox.py::test_embeds` calls the real Gemini API** in a default `pytest` run.
- **Ingestion only reads `docs/`.** Fetching from SEC is commented out, and `--year` and `--ticker` are ignored.

## Known failing tests

| Test | Why |
|---|---|
| `test_chunk_golden.py`, case 06 | Expects "The following graph…" to move with its table. Parked |
| `test_ingest_cli.py::test_load_documents_valid` | Passes a year and ticker to `load_documents()`, which takes none. Waits for the SEC fetch |

## Next

Baseline: BM25 against the current vector search on 20 questions, before any more chunker changes.
