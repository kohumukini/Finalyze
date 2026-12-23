# Roadmap

The order of work and what "done" means for each phase. Day-to-day status is in [CURRENT.md](CURRENT.md).

Phases 2–5 come from the [README](../README.md) roadmap. Phase 1, the ordering, and the "done when" checks are proposed here and can be changed.

## Done

- [x] Full-stack MVP: static frontend, FastAPI, pgvector, Groq, hosted on Render
- [x] Gatekeeper with multi-query generation
- [x] Markdown answers and client-side conversation history (one bug open, see Phase 1)
- [x] 10-K markdown cleaner, checked against 15 real filings
- [x] Table-aware chunker

## Phase 1: Get back to a working baseline

The current branch cannot ingest or retrieve. Details for each item are in [CURRENT.md](CURRENT.md).

- [ ] Fix the `document_name` mismatch between the schema and the code that uses it
- [ ] Make `ingest.py` importable
- [ ] Make the dev container set itself up from a clean build
- [ ] Get the test suite passing, with tests aimed at the current chunker
- [ ] Send the user's real message in chat history

**Done when:** a fresh container builds, the default `pytest` run passes without network access, and `/chat/model` can query the database without a schema error.

## Phase 2: One-command ingestion

- [ ] Finish `python -m backend.services.ingest --year 2026 --ticker COST`
- [ ] Store filing metadata (ticker, CIK, dates, accession number) from the filing that was requested
- [ ] Skip unchanged filings; replace changed ones without leaving partial data
- [ ] Cover the flow with offline tests

**Done when:** one command takes a filing from SEC to searchable chunks, and running it again does nothing.

**Depends on:** Phase 1.

## Phase 3: Reset, re-ingest, and release

- [ ] Choose the 5–10 target companies and the years to cover
- [ ] Reset the database and ingest that set
- [ ] Check retrieval with a small set of real questions, including the 0.4 distance cutoff
- [ ] Merge to `main` and confirm the Render deployment

**Done when:** the deployed app answers and cites questions about every ingested company.

**Depends on:** Phase 2. The reset deletes production data, so confirm ingestion works locally first.

## Phase 4: XBRL lookup for exact figures

- [ ] Decide which figures to support and how a question is routed to them
- [ ] Store structured values with company, period, and unit
- [ ] Return exact figures alongside cited text

**Done when:** a question like "What was Costco's 2025 gross margin?" is answered from structured data, for the correct year.

**Depends on:** Phase 3. The 2026-12-07 decision left XBRL out of the MVP, so record a new decision when this starts.

## Phase 5: Frontend migration

- [ ] Settle the framework (see open decisions)
- [ ] Rebuild the chat page in React, TypeScript, and Tailwind
- [ ] Show cited sources, and style refusals differently. The API already returns both `sources` and `route`
- [ ] Replace the placeholder landing page

**Done when:** the new frontend replaces `frontend/` in production.

**Depends on:** nothing in Phase 4, so the two can swap.

## Open decisions

| Decision | Needed by | Notes |
|---|---|---|
| Where does a chunk get its document name? | Phase 1 | Join to `documents`, or restore the column. See [CURRENT.md](CURRENT.md) |
| Dependency management | Phase 1 | The dev container expects a uv project; the repo has requirements files |
| Next.js or Vite | Phase 5 | `feat/react_migration` uses Next.js; the dev container forwards Vite's port |
| Server-side chat history | Unscheduled | Would replace the temporary client-side approach |

## Out of scope for now

- 10-Q, 8-K, and proxy filings
- Comparisons between companies
- Financial advice, predictions, or opinions
