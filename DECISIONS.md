# Architecture Decision Records

Decisions made when building Finalyze, newest first. Each record contains what was chosen, what was rejected, and the cost.

>[!NOTE]
> UNIQUE entries may lack #/5 fields (context, decision, rejected, cost, status) or may have alternative fields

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

## 2026-11/30 — Limiting scope creep within functions [UNIQUE]

**Context:** Each function within Finalyze has had significant scope creep. Instances of these functions (clean_markdown, split_text, chunk_section, etc.) had no defined boundary set

**Decision:** Implement documentation and explicitly set boundaries for each function

**Cost of Inaction:** Functions experience scope creep during TDD if boundaries are unclear. Every fix implemented is a patch that further delays function implementation

**Status:** Active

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
