# Architecture

How Finalyze is put together, and the rules that keep it consistent. Describes the code as of 2026-12-23 (`563b716`).

- What is broken or in progress: [CURRENT.md](CURRENT.md)
- What comes next: [ROADMAP.md](ROADMAP.md)
- Tools and versions: [TECH-STACK.md](TECH-STACK.md)
- Why past choices were made: [DECISIONS.md](../DECISIONS.md)

## System at a glance

Finalyze answers questions about SEC 10-K filings, using only the text of those filings and citing the passages used. It has two paths that meet at the database:

```text
Ingestion (offline, command line)
  edgartools -> clean_markdown -> chunk_document -> embed_chunks -> Postgres + pgvector

Query (online, HTTP)
  browser -> POST /chat/model -> gatekeeper -> embed queries -> vector search -> answer -> cited sources
```

The RAG pipeline is written by hand on purpose. There is no LangChain or LlamaIndex.

## Code map

| Path | Responsibility |
|---|---|
| `backend/app.py` | App setup: CORS, rate-limit handler, routers, `/health`, static frontend |
| `backend/routers/` | HTTP layer: `chat.py`, `documents.py` |
| `backend/services/ingest.py` | Ingestion command: fetch, clean, chunk, embed, store |
| `backend/services/chunk.py` | Markdown cleaner and chunker |
| `backend/services/embed.py` | Gemini embeddings, for both chunks and queries |
| `backend/services/search.py` | Vector search and the catalog of filing details for the gatekeeper |
| `backend/services/llm.py` | Groq client, gatekeeper call, answer call |
| `backend/services/response_generator.py` | Builds the answer prompt, extracts citations |
| `backend/services/prompts.py` | Every prompt in the system |
| `backend/core/` | Config, database models, Pydantic schemas, logging, utilities |
| `backend/tests/` | Unit, golden-master, and real-filing invariant tests |
| `frontend/` | Static pages. The chat UI is `test_rag.html` + `chat.js`; `index.html` is a placeholder |

## Query path

1. **Validate.** `ChatRequest` limits the message to 1,000 characters and history to 10 messages. Only `user` and `assistant` roles are accepted, so a forged `system` message gets a 422.
2. **Gatekeeper** (`gpt-oss-20b`). Sees each filing's name, company, ticker, dates, and outline (its parts and items), plus the last 4 history messages, and the question. Returns one of three routes as JSON:

   | Route | Meaning | Result |
   |---|---|---|
   | `refuse` | Out of scope, advice, cross-company comparison, abuse, injection | Its message is returned; pipeline stops |
   | `direct` | Greeting, or a question about the service, what a 10-K is, or a filing's details or sections | Its message is returned; pipeline stops |
   | `rag` | The filings could answer it | Returns `main_query` plus 0–3 `sub_queries` |

3. **Retrieve.** Each query is embedded and fetches its 4 nearest chunks by cosine distance. Results are de-duplicated, anything beyond distance 0.4 is dropped, and the best 4 overall are kept. If none remain, the user is told nothing relevant was found.
4. **Answer** (`gpt-oss-120b`). Receives the system prompt, the history, and the excerpts labelled by chunk id.
5. **Cite.** Only retrieved chunks that the answer actually cites are returned as `sources`. Any other citation is removed from the answer, and the model's built-in style (`[1†L1-L9]`) is reduced to `[1]`.

Any failure in steps 2–4 is logged and returned as a 502.

## Ingestion path

This is the intended flow. The stages exist, but the command connecting them is unfinished ([CURRENT.md](CURRENT.md)).

1. **Fetch** one 10-K as markdown from edgartools, by `--year` (the calendar year it was filed) and `--ticker`.
2. **Clean** (`clean_markdown`): remove footers, images, and table-of-contents links; repair bullets, false headings, and split sentences.
3. **Chunk** (`chunk_document`): split by PART, then by Item and block.
   - Each chunk starts with a breadcrumb such as `[PART II | Item 7]`.
   - Prose is capped at 2,000 characters, with roughly 100 characters of overlap when a block must be split.
   - Tables over 1,300 characters split between rows into pieces of about 1,000. Each piece repeats the header row, the titles above the table, and any lead-in. Footnotes and short lines below it join the last piece if they fit.
   - Only the first three PARTs are kept, so Part IV is dropped. A filing with no `# PART` heading produces no chunks, which ingestion treats as an error.
4. **Embed** in batches of 32, pausing 21 seconds between batches to respect Gemini limits.
5. **Store** the document and its chunks. A SHA-256 fingerprint of the chunks, embedding model, and dimensions lets an unchanged document be skipped.

## Data model

```text
documents                         document_chunks
  document_id    PK          1─∞    chunk_id      PK
  document_name  unique             document_id   FK -> documents
  timestamp                         content
  content        full markdown      embedding     vector(768)
  metadata       JSONB
```

- Deleting a document through the ORM deletes its chunks.
- Tables are created at startup with `create_all`, which never alters an existing table. There is no migration tool, so a schema change needs a manual change or a reset.
- There is no vector index. Every search scans all chunks.

## Planned: one filing per conversation

Not built yet. This is [Phase 1C](ROADMAP.md).

Today every question searches all filings. The plan is for the user to choose one 10-K first, and for the whole conversation to stay inside it:

| Endpoint (proposed) | Returns |
|---|---|
| `GET /docs` | Names and ids of the stored filings |
| `GET /docs/{document_id}` | One filing's metadata: summary, link, starter questions |
| `POST /chat/{document_id}` | An answer drawn from that filing only |

- **Isolation belongs in the search query.** Filter chunks by `document_id` in SQL. Asking the model to ignore other filings is not isolation.
- **The gatekeeper gets one filing, not a catalog.** Its prompt stays the same size however many filings are stored.
- **Comparisons go away.** Both prompts currently allow comparing two years of the same company. That needs two filings, so the wording must change. A single 10-K still shows earlier years beside the current one, so many trend questions still work.
- **Sub-queries stay useful** for questions with several parts, but no longer for one search per document.
- **History belongs to one filing.** Clear it when the user switches, or earlier answers carry another filing's facts into the new chat.
- **Being stored means being available.** Filings are checked before they reach production, so no "verified" flag is needed.

## Planned: document metadata

Not built yet. This supports the first-time user experience in [Phase 1D](ROADMAP.md).

Today the gatekeeper sees each filing's name, company, ticker, dates, and outline, so it can describe a filing's structure but not summarise it. The plan is to give it the chosen filing's details, read from `documents.metadata`:

| Field | Source | Used for |
|---|---|---|
| Title, company, fiscal year | edgartools | Naming the document properly |
| Link to the filing | edgartools | "Can I see the original?" |
| Summary | Gemini, once at ingestion | "What is this document?" |
| Starter questions | Gemini, once at ingestion | "What can I ask?" and suggestions in the UI |

The metadata is fixed once written. Nothing regenerates it while the app is running:

```text
fetch -> clean -> Gemini writes summary + questions -> person checks -> chunk -> embed -> store
```

The definition of a 10-K is the same for every filing, so it is shared text rather than metadata. Draft:

> A 10-K is the yearly report that most U.S. public companies must file with the SEC, the U.S. markets regulator. It explains what the company does, the risks it faces, and how much money it made and spent, with audited financial statements.

Questions the metadata can answer take the `direct` route. Anything needing the filing's contents still takes `rag`, so detailed claims stay cited.

What has to change with it:

- **Gatekeeper prompt.** The `direct` route currently forbids stating facts from documents and allows three sentences. "What is a 10-K?" must also count as in scope.
- **Reply length.** Gatekeeper messages are capped at 500 characters in `schema.py`, and at 400 in the prompt.
- **Fencing.** Fence the metadata once it holds model-written summaries, as `prompts.py` already notes.
- **Links.** The backend should attach the URL from metadata, rather than the model typing it.
- **Frontend access.** Starter questions must be available before the first message. They come from the single-filing endpoint above.
- **Prompt size.** The metadata goes into every gatekeeper call, so keep summaries to a few sentences.

## HTTP API

| Endpoint | Purpose | Rate limited |
|---|---|---|
| `POST /chat/model` | Ask a question | Yes, 5/minute per IP by default |
| `GET /docs` | List filings with their ticker and SEC link, shown beside the chat heading | No |
| `GET /health` | Liveness only; does not check the database | No |
| `GET /` | Static frontend, unless `SERVE_FRONTEND` is off | No |

FastAPI's own API docs pages are disabled, which is why `/docs` is free for documents.

## Rules to preserve

- **Prompts live only in `prompts.py`**, and are never run through `str.format` because they contain literal braces.
- **Untrusted text is fenced** with `fence()`, which uses a new random id per call. Fence labels must match the prompt wording.
- **Citation labels are chunk ids.** The context format, the system prompt, and the citation pattern must agree.
- **Gatekeeper prompt and schema change together.** Its JSON must match `Refuse`, `Direct`, or `RAG`.
- **`EMBEDDING_DIMENSIONS` is the single source of truth** for the column size and the Gemini output. Changing it, or the embedding model, means re-ingesting everything.
- **One Gemini `Content` per text.** Passing a plain list of strings merges them into a single vector.
- **Each function keeps a stated boundary** (see the 2026-11-30 decision).
- **Fail hard and loud**, per [claude.md](../claude.md).

## Known limitations

- **Client-held history.** A client can alter earlier assistant messages. Accepted as temporary in the 2026-12-14 decision.
- **Startup hides database failure.** `app.py` logs the error and keeps serving, which conflicts with "fail hard".
- **Exact figures.** Embeddings find the right topic, not the right year's number. Structured XBRL lookup is the planned answer.
