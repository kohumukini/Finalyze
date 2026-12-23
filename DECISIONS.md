# Architecture Decision Records

Decisions made when building Finalyze, newest first. Each record contains what was chosen, what was rejected, and the cost.

>[!NOTE]
> UNIQUE entries may lack #/5 fields (context, decision, rejected, cost, status) or may have alternative fields

<!-- Template -->

<!-- 
## YYYY-MM-DD — Decision title

* **Status:** Does the change still exist? Or has it been overwritten?
* **Context:** Context describing the piece
* **Decision:** Decision implemented
* **Rejected:** Alternatives Rejected
* **Trade-offs / Cost:** What did choosing this decision cost

* [Optional] **Result:** What was the result?

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-23 — Improve the static frontend before migrating

* **Status:** Active (not implemented)
* **Context:** The static webpage is how the application is tested and presented. Migrating first would hold back every other update until the new frontend was ready. Delaying migration till the backend is complete also limits user interactivity with proceeding versions
* **Decision:** Update the static pages in small steps until they meet the basic requirements, then migrate
* **Rejected:** Migrating to React/TypeScript first, Migrating to React/TypeScript after internal milestones are met 
* **Trade-offs / Cost:** Some interface work will be done twice

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-23 — Gemini writes fixed filing metadata at ingestion

* **Status:** Active (not implemented)
* **Context:** Each filing needs a summary and starter questions. This is a demo with a small set of filings that do not change
* **Decision:** Gemini reads each filing once, before embedding, and the result is stored. A person checks it before the filing goes into production
* **Rejected:** Generating summaries while the app is running — adds cost and delay for content that never changes
* **Trade-offs / Cost:** Adding a filing takes a manual check. Improving the summary prompt means running it again for each filing

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-23 — Design for people new to financial reports

* **Status:** Active (not implemented)
* **Context:** We assumed users would have a finance background. A mentor testing the app did not know what the document was, what to ask, or what a 10-K looks like and needed information before prompting
* **Decision:** Design for a general audience. Store a summary, a link to the filing, and starter questions as document metadata, and let the gatekeeper read it to answer simple questions without retrieval
* **Rejected:** Finance professionals as the only audience — limits who can use the project
* **Trade-offs / Cost:** Each filing needs a summary and starter questions written and checked. The gatekeeper prompt grows with every document

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-23 — One filing per conversation

* **Status:** Active (not implemented)
* **Context:** Every question currently searches all filings, so an answer can mix sources. Ingestion of filings is decided to be manual
* **Decision:** `GET /docs` lists the stored filings. The user picks one, and a dynamic endpoint limits the conversation scope to it
* **Rejected:** Searching all filings at once. Also a "verified" flag, because only checked filings are stored in production
* **Trade-offs / Cost:** Users cannot compare filings, including two years of the same company, which the prompts allow today

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-23 — Document names come from the documents table

* **Status:** Active (not implemented)
* **Context:** `document_name` was removed from `document_chunks`, but search and ingestion still depend on it
* **Decision:** Take the name from `documents`
* **Rejected:** Restoring the column on each chunk — simpler queries, but the same name is stored many times and can fall out of step
* **Trade-offs / Cost:** Getting a chunk's name needs a join, or the document loaded alongside it

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-14 — Client-supplied chat history

* **Status:** Active (Temporary)
* **Context:** The chat endpoint accepts a conversation history parameter and forwards it to downstream models to maintain context. This history can be managed either on the client or stored on the server.
* **Decision:** Store chat history client-side inside an array of message objects passed with each request
* **Rejected:** Server-side session & storage
* **Trade-offs / Cost:**
  * **Security:** Clients can modify previous model response or inject unauthorized prompts
  * **Payload Size:** Long conversations will increase request bandwidth over time

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-12-07 — Reduce project scope: Limit MVP ingestion to 10-K reports

* **Status:** Active
* **Context:** Public companies file 17+ different types of financial documents available via `edgartools`. Accurately cleaning, chunking, and parsing complex SEC filings is the primary technical hurdle for this project.
* **Decision:** Restrict MVP data ingestion strictly to annual **10-K reports** from a curated subset of companies (e.g., 5–10 target tickers).
* **Rejected:** Quarterly reports (10-Q), current reports (8-K), proxy statements, and standalone XBRL financial statement feeds.
* **Trade-offs / Cost:** Users cannot query intra-year performance (quarterly trends) or breaking material events (8-K).

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-11/30 — Limiting scope creep within functions [UNIQUE]

* **Status:** Active
* **Context:** Each function within Finalyze has had significant scope creep. Instances of these functions (clean_markdown, split_text, chunk_section, etc.) had no defined boundary set

* **Decision:** Implement documentation and explicitly set boundaries for each function

* **Cost of Inaction:** Functions experience scope creep during TDD if boundaries are unclear. Every fix implemented is a patch that further delays function implementation

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-11-27 — Structure-aware chunker over library splitter

* **Status:** Active
* **Context:** Finalyze ingests SEC filings. (RAG) Meaning lives in tables and headers. Generic character splitter cuts through both

* **Decision:** Hand-rolled chunker that splits documents on doc structure and maintains header breadcrumbs in each chunk

* **Rejected:** RecursiveCharacterTextSplitter — Easily adopted, but splits mid-table and drops section content. Does not work with filings

* **Trade-offs / Cost:** More code & edge cases. Covered by a test suite of golden master tests across 15 real 10-K reports
