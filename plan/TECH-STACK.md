# Tech Stack

What Finalyze uses, which version, and why. Versions are from `pyproject.toml` on 2026-12-23. That file is the source of truth, and `uv.lock` pins everything beneath it.

## In use

### Backend

| Tool | Version | Role |
|---|---|---|
| Python | 3.14 | Language, set in `.python-version` |
| uv | – | Installs Python packages and runs commands in the project environment |
| FastAPI | 0.168.4 | HTTP API |
| Uvicorn | 0.58.0 | Server |
| Pydantic | 2.14.4 | Validates requests, responses, and gatekeeper output |
| SQLAlchemy | 2.0.59 | Database access (synchronous) |
| psycopg2-binary | 2.9.13 | Postgres driver |
| SlowAPI | 0.1.10 | Rate limiting, counted in memory per process |
| python-dotenv | 1.2.4 | Loads `.env` |
| NumPy | 2.5.5 | Not imported by the app code; pinned as a direct dependency |

### Data and models

| Tool | Version | Role |
|---|---|---|
| PostgreSQL + pgvector | 18 + 0.8.7 in the dev container; Python client 0.5.1 | Stores documents and vectors together, so no separate vector database is needed |
| edgartools | 6.7.0 | Downloads 10-K filings from SEC as markdown |
| Groq | SDK 1.7.0 | `openai/gpt-oss-120b` for answers, `openai/gpt-oss-20b` for the gatekeeper |
| Gemini | SDK 3.12.0 | `gemini-embedding-2`, 768 dimensions |

### Frontend

Plain HTML, CSS, and JavaScript with no build step. `marked` 18.4.1 renders answers and DOMPurify 3.5.1 sanitises them; both load from a CDN.

### Testing and hosting

| Tool | Version | Role |
|---|---|---|
| pytest | 9.2.0 | Tests; those marked `live` are skipped by default |
| SciPy | 1.18.1 | Embedding comparison in `test_sandbox.py` |
| Render | – | Hosts the app and Postgres. The GitHub Actions deploy workflow is commented out |
| Dev container | – | Python, Node 26, uv, and Postgres with pgvector, published on port 5432 |

## Planned

| Tool | Status |
|---|---|
| Vite, React, TypeScript, Tailwind | Planned, after the static frontend covers the basics. The dev container already forwards Vite's port, 5173 |
| Gemini text model | Planned, to write filing summaries at ingestion. Model not chosen |
| XBRL data | Planned, for exact figures |
| Ruff | Editor extension only; no project config or dependency |

## Chosen against

| Option | Reason |
|---|---|
| LangChain, LlamaIndex | The project exists to learn how RAG works internally |
| `RecursiveCharacterTextSplitter` | Splits through tables and drops section context |
| Hugging Face embeddings | Replaced by Gemini |
| Next.js | A full-stack framework; FastAPI already is the backend, so it widens scope. The starter on `feat/react_migration` will not be used |
| pip requirements files | Replaced by uv |

See [DECISIONS.md](../DECISIONS.md) for the recorded decisions.

## Environment variables

Set in `.env`, which is not committed.

| Variable | Needed for | Default |
|---|---|---|
| `EXTERNAL_URL` | Everything. Postgres connection string; the app will not start without it | – |
| `GROQ_API_KEY` | Chat | – |
| `GEMINI_API_KEY` | Chat and ingestion | – |
| `IDENTITY_FIRST`, `IDENTITY_LAST`, `IDENTITY_EMAIL` | Ingestion. SEC requires callers to identify themselves | – |
| `GROQ_CHAT_MODEL` | Answer model | `openai/gpt-oss-120b` |
| `HELPER_MODEL` | Gatekeeper model | `openai/gpt-oss-20b` |
| `EMBEDDING_MODEL` | Embeddings; changing it means re-ingesting | `gemini-embedding-2` |
| `DEFAULT_TEMPERATURE` | Both Groq models | `0.1` |
| `MAX_TOKENS` | Answer length | `3000` |
| `RATE_LIMIT` | Chat endpoint | `5/minute` |
| `CORS_ALLOW_ORIGINS` | Allowed origins, comma-separated | `*` |
| `SERVE_FRONTEND` | Serve `frontend/` from FastAPI | `true` |

Chunk sizes, overlap, `MAX_DISTANCE`, and top-k are constants in [config.py](../backend/core/config.py), not environment variables.

## External limits

- **Gemini**, as noted in `embed.py`: 100 requests and 30,000 tokens per minute, 1,000 requests per day. This is why ingestion pauses between batches.
- **Groq**: the client times out after 60 seconds for answers and 10 seconds for the gatekeeper.

## Commands

```bash
uv sync                                 # install, including test tools
uv add <package>                        # add a dependency (--dev for test tools)
uv run uvicorn backend.app:app --reload # run the app on port 8000
uv run pytest                           # run tests, except live ones
uv run python -m backend.tests.seed     # download the 15 test filings from SEC
```

The seed script reads the `IDENTITY_*` variables from the shell; it does not load `.env` itself.
