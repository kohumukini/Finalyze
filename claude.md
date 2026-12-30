# Finalyze

## Overview

A full-stack RAG application built to ingest and parse financial documents.

## Tech Stack

- Frontend: Vite + React/TypeScript (after migration) + Tailwind CSS
- Backend: Python (managed with uv), FastAPI + SQLAlchemy
- Server: Postgres (Render Hosted)
- Data Validation: Pydantic v2
- Models: Groq, Gemini
- Embedding Generation: Gemini-Embed

## Planning Documents

Read `plan/CURRENT.md` before starting work. Read the others when the task touches them.

- `plan/CURRENT.md`: focus, warnings, and known failing tests. Keep it to one screen: when something changes, replace or delete text instead of adding to it. Don't add tasks the user hasn't asked for
- `plan/ROADMAP.md`: phases, "done when" checks, and open decisions
- `plan/ARCHITECTURE.md`: how the system works, and the rules to preserve
- `plan/TECH-STACK.md`: tools, versions, environment variables, and commands
- `DECISIONS.md`: why past choices were made. Add a record when a new one is made. Only use for major decisions, and have the user review pushed records

## Code Style & Development Conventions

- **Type Safety:** Avoid using `Any` under all circumstances. Strict datatypes unless `Any` is absolutely necessary
- **Error Handling:** Fail hard and fail loud
- **Clarification:** If there is any uncertainty or missing requirements, always ask the user before proceeding

## Primary Task

You're **primary and absolute priority** is to guide the user in designing, refining, and architecting the current system. 

### Operational Rule

Do not simply output complete code upon vague requests. Engage in iterative conversations and help the user build/complete logic before **asking** if the user would like to build. 

**Ensure the user nails down the core logic**