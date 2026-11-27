# Architecture Decision Records

Decisions made when building Finalyze, newest first. Each record contains what was chosen, what was rejected, and the cost. 

<!-- Template -->

<!-- 
## YYYY-MM-DD — Decision title

**Context:** Context describing the piece 

**Decision:** Decision implemented

**Rejected:** Alternatives Rejected

**Cost:** What did choosing this decision cost

**Status:** Does the change still exist? Or has it been overwritten?

[Optional] **Result:** What was the result? 

-->

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## 2026-11-27 — Structure-aware chunker over library splitter

**Context:** Finalyze ingests SEC filings. (RAG) Meaning lives in tables and headers. Generic character splitter cuts through both

**Decision:** Hand-rolled chunker that splits documents on doc structure and maintains header breadcrumbs in each chunk

**Rejected:** RecursiveCharacterTextSplitter — Easily adopted, but splits mid-table and drops section content. Does not work with filings

**Cost:** More code & edge cases. Covered by a test suite of golden master tests across 15 real 10-K reports

**Status:** Active

<!--
    DECISION 
    RECORD
    SPLITTER
-->

## YYYY-MM-DD — Decision title

**Context:** Context describing the piece 

**Decision:** Decision implemented

**Rejected:** Alternatives Rejected

**Cost:** What did choosing this decision cost

**Status:** Does the change still exist? Or has it been overwritten?