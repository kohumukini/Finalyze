from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    AliasPath,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    TypeAdapter,
)

from .utils.validators import dedupe_strings

TrimmedShortStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        # Adjusted to 100 char over prompt to allow for breathing room
        max_length=500
    )
]

# Longer than TrimmedShortStr so a direct reply can list every section of a filing
TrimmedLongStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)
]

# 0-3 extra search queries (main_query is the 4th). Order of checks: each item is stripped and must be
# non-empty -> repeats are dropped (case-insensitive) -> the list is length-checked (max 3).
# Wrong types fail validation.
UniqueCleanList = Annotated[
    list[TrimmedShortStr],
    AfterValidator(dedupe_strings),
    Field(max_length=3)
]

# A stored filing as returned by GET /docs. The full text is left out: it is large and the page does not use it.
# ticker / filing_url: None for rows stored before ingestion saved filing details.
class DocumentItem(BaseModel):
    document_id: int
    document_name: str
    timestamp: datetime | None = None
    ticker: str | None = None
    filing_url: HttpUrl | None = None

# One PART of a filing and its Items, in filing order. Built from the headings during ingestion.
# item_count is stored because models miscount lists.
class OutlinePart(BaseModel):
    part: str
    item_count: int
    items: list[str]

# Contents of documents.metadata (JSONB). Validated by ingestion before it is stored.
# fingerprint: SHA-256 of the chunks and embedding settings, used to skip unchanged filings.
# company to filing_url come from the hand-checked .json file beside each filing in docs/.
# period_of_report: last day of the fiscal year. filing_url: the report itself, not SEC's index page.
class DocumentMetadata(BaseModel):
    document_name: str = Field(min_length=1)
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    company: str = Field(min_length=1)
    ticker: str = Field(min_length=1)
    period_of_report: date
    filing_date: date
    filing_url: HttpUrl
    outline: list[OutlinePart] = Field(min_length=1)

# What the gatekeeper sees of each stored filing. Fields not listed here, such as the fingerprint
# and the link, never reach the model. Optional because older rows only have a name.
class CatalogEntry(BaseModel):
    document_name: str
    company: str | None = None
    ticker: str | None = None
    period_of_report: date | None = None
    filing_date: date | None = None
    outline: list[OutlinePart] | None = None

# Stores chat message data. 
# For storing 1 message earlier for chat history
# 'assistant' tag implemented to refuse smuggled data
class Message(BaseModel):
    role: Literal['user', 'assistant']
    content: str = Field(max_length=4000)

# HTTP IN - body of POST /chat/model.
# message: the user's new question.
# previous_conversation: earlier turns, oldest first, capped at 10.
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    previous_conversation: list[Message] = Field(default_factory=list, max_length=10)

# HTTP OUT (nested) - one passage the answer cites. Built by the backend from chunks the model
# actually cited, never written by the model.
# id: the chunk_id, also the [n] label used inside the response text, so a "[27]" in the text maps to the Source with id 27
# document_name / section: passage citation (e.g. "Coca-Cola FY2023 10-K", "Item 7").
# excerpt: chunk text, so the UI can show what the answer was based on.
class Source(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    
    # Maps with chunk_id
    id: int = Field(validation_alias="chunk_id")
    
    # Maps with chunk.document.document_name
    document_name: str = Field(validation_alias=AliasPath("document", "document_name"))
    section: str | None = None
    
    # Maps with content
    excerpt: str = Field(validation_alias="content")

# HTTP OUT - what the browser receives from POST /chat/model.
# response: the answer text (or the refusal / greeting text).
# route: which path the gatekeeper chose, so the UI can style a refusal differently from an answer.
# sources: the passages cited in `response`; an empty list for refuse and direct routes.
class ChatResponse(BaseModel):
    response: str
    route: Literal['refuse', 'direct', 'rag']
    sources: list[Source] = Field(default_factory=list)

# GATEKEEPER OUTPUT (LLM JSON, not HTTP) - the request is junk, abusive, an injection attempt,
# or out of scope. `message` is shown to the user as-is. Sent back with route="refuse".
class Refuse(BaseModel):
    route: Literal['refuse']
    message: TrimmedShortStr

# GATEKEEPER OUTPUT (LLM JSON, not HTTP) - no retrieval needed: a greeting, a "what can you do" question,
# or a question about a filing's details or sections, which the catalog answers.
# `message` is the gatekeeper's own reply, shown to the user as-is. Sent back with route="direct".
class Direct(BaseModel):
    route: Literal['direct']
    message: TrimmedLongStr

# GATEKEEPER OUTPUT (LLM JSON, not HTTP) - the question needs the documents, so retrieval runs.
# main_query: the user's question rewritten to stand alone. sub_queries: 0-3 extra searches ([] when not needed).
class RAG(BaseModel):
    route: Literal['rag']
    main_query: TrimmedShortStr
    sub_queries: UniqueCleanList = Field(default_factory=list)

GatekeeperDecision = Annotated[Refuse | Direct | RAG, Field(discriminator='route')]
gatekeeper_adapter = TypeAdapter(GatekeeperDecision)