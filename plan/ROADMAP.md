# Roadmap

The order of work and what "done" means for each phase. Day-to-day status is in [CURRENT.md](CURRENT.md).

**Audience:** anyone curious about a company, including people who have never opened a financial report. We first assumed finance professionals. A mentor's trial showed otherwise: he did not know what the document was, what to ask, or what a 10-K looks like.

## Done

- [x] Full-stack MVP: static frontend, FastAPI, pgvector, Groq, hosted on Render
- [x] Gatekeeper with multi-query generation
- [x] Markdown answers and client-side conversation history (one bug open, see 1A)
- [x] 10-K markdown cleaner, checked against 15 real filings
- [x] Table-aware chunker
- [x] Dependencies managed with uv

## Phase 1: Working baseline

The app works, and a first-time user can tell what it is and what to ask. Do the parts in order, since each one builds on the last.

### 1A. Repair

The current branch cannot ingest or retrieve. Details are in [CURRENT.md](CURRENT.md).

- [ ] Get document names from the `documents` table instead of from chunks
- [ ] Make `ingest.py` importable
- [x] Give the dev container a Postgres image that includes pgvector (takes effect on rebuild)
- [ ] Get the test suite passing, with tests aimed at the current chunker
- [ ] Send the user's real message in chat history

### 1B. One-command ingestion

- [ ] Finish `python -m backend.services.ingest --year 2026 --ticker COST`
- [ ] Store filing metadata from the filing that was requested: title, company, ticker, CIK, dates, accession number, link
- [ ] Before embedding, have Gemini read the filing and write a plain-language summary and a few starter questions. Store them as fixed metadata
- [ ] Check each filing and its metadata by hand before it goes into the production database, so everything stored there is safe to show
- [ ] Skip unchanged filings; replace changed ones without leaving partial data
- [ ] Cover the flow with offline tests

### 1C. One filing per conversation

The user picks a filing, and everything after that is limited to it ([design](ARCHITECTURE.md#planned-one-filing-per-conversation)).

- [ ] Make `GET /docs` list the stored filings by name, without their full text
- [ ] Add an endpoint for a single filing's metadata
- [ ] Replace `POST /chat/model` with a chat endpoint for one filing, and return 404 for an unknown one
- [ ] Search only that filing's chunks
- [ ] Give the gatekeeper that filing's metadata instead of the full catalog
- [ ] Remove comparisons between documents from both prompts
- [ ] Test that a chat about one filing never returns another filing's text

### 1D. First-time user experience

- [ ] Explain what a 10-K is, in plain language
- [ ] Let the gatekeeper answer simple questions from the metadata, without retrieval ([design](ARCHITECTURE.md#planned-document-metadata))
- [ ] Link to the original filing on SEC when the user asks
- [ ] Use fairly plain language in answers and refusals

In the current static frontend:

- [ ] Replace the placeholder landing page with a line on what Finalyze does and the list of available filings
- [ ] Let the user pick a filing, then have the landing page query box open that filing's chat with their question
- [ ] Clear the conversation when the user switches filings
- [ ] Show starter questions as buttons, before the user types anything
- [ ] Improve colours and contrast so the interface is easy to read
- [ ] Give buttons and inputs clear hover, focus, loading, and error states
- [ ] Remove or connect controls that do nothing, such as "Settings"

**Phase 1 is done when:**

- A fresh container builds, and the default `pytest` run passes without network access.
- One command takes a filing from SEC to searchable chunks, and running it again does nothing.
- A conversation about one filing never draws on another.
- Someone with no finance background, given only the URL, can say what the document is, open the original, and get a useful answer without help. Repeat the mentor's trial to check.

## Phase 2: Reset, re-ingest, and release

- [ ] Choose the 5–10 target companies and the years to cover
- [ ] Reset the database and ingest that set
- [ ] Check retrieval with a small set of real questions, including the 0.4 distance cutoff
- [ ] Change Render to install with uv rather than `requirements.txt`. The merge to `main` waits for this
- [ ] Merge to `main` and confirm the deployment

**Done when:** the deployed app answers and cites questions about every ingested company.

**Depends on:** Phase 1. The reset deletes production data, so confirm ingestion works locally first.

## Phase 3: XBRL lookup for exact figures

- [ ] Decide which figures to support and how a question is routed to them
- [ ] Store structured values with company, period, and unit
- [ ] Return exact figures alongside cited text

**Done when:** a question like "What was Costco's 2025 gross margin?" is answered from structured data, for the correct year.

**Depends on:** Phase 2. The 2026-12-07 decision left XBRL out of the MVP, so record a new decision when this starts.

## Phase 4: Frontend migration

Start only once the static frontend meets the basic requirements in 1D. Until then it is updated in small steps, so the latest work can always be tested and presented.

- [ ] Rebuild the landing and chat pages with Vite, React, TypeScript, and Tailwind
- [ ] Show cited sources, and style refusals differently. The API already returns both `sources` and `route`
- [ ] Carry over the first-time user experience from 1D

**Done when:** the new frontend replaces `frontend/` in production.

**Depends on:** Phase 1D. Nothing in Phase 3, so the two can swap.

## Open decisions

| Decision | Needed by | Recommendation |
|---|---|---|
| Which Gemini text model writes the summaries, and what does it read? | 1B | The embedding model cannot write text, so this needs a second model setting. Filings run from about 220,000 to 590,000 characters, so check the limits first; Item 1 (Business) may be enough |
| How does checked metadata reach production? | 1B | Save it to a file in the repo and have ingestion load it. Running Gemini again against production would write new, unchecked text |
| What do the endpoints look like? | 1C | `GET /docs`, `GET /docs/{document_id}`, and `POST /chat/{document_id}` |
| Where does the 10-K definition live? | 1D | One shared text, not a copy per document, because it is the same for every 10-K |
| How does a link reach the user? | 1D | The backend adds it from metadata. A model that retypes a URL can get it wrong |
| Which link: the filing's index page or the report itself? | 1B | The report. In edgartools, `.url` is the index page and `.filing_url` is the report |
| Is a `documents.txt` file needed? | 1B | Not for names, which `documents` already holds. It could be useful as the list of filings to ingest |
| Server-side chat history | Unscheduled | Would replace the temporary client-side approach |

## Deferred

- Saved conversations on the front page, which was the original idea for it. It needs storage and a way to tell users apart

## Out of scope for now

- 10-Q, 8-K, and proxy filings
- Comparisons between filings, including two years of the same company
- Financial advice, predictions, or opinions
