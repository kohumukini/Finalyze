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
