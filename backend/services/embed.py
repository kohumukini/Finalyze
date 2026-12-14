from google import genai
from google.genai import types

from time import sleep

from ..core.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, GOOGLE_KEY
from ..core.logger import get_logger

logger = get_logger(__name__)

# The Gemini API Limitations: 
# 100 Requests Per Minute
# 30k Tokens Per Minute
# 1k Requests Per Day
BATCH_SIZE = 32
SLEEP_TIME = 21

_gemini_client: genai.Client | None = None

def _get_gemini_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        if not GOOGLE_KEY:
            logger.error("[GenAI Client] Gemini client failed to load")
            raise RuntimeError("GEMINI API KEY NOT FOUND\n")

        _gemini_client = genai.Client(
            api_key=GOOGLE_KEY,
            http_options=types.HttpOptions( #
                timeout=10_000,  # milliseconds. How long the client is willing to wait. 10 seconds per try
                retry_options=types.HttpRetryOptions(attempts=3), # Willing to retry 3 times
            ),
        )
        logger.info("[GenAI Client] Gemini client successfully loaded")
    return _gemini_client

def embed_chunks(texts: list[str]) -> list[list[float]]:
    """Embed each text into one EMBEDDING_DIMENSIONS-long vector, in input order."""
    if any(not text.strip() for text in texts):
        raise ValueError("embed_chunks received an empty or whitespace-only text")

    client = _get_gemini_client()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start:start + BATCH_SIZE]
        # gemini-embedding-2 merges a plain list of strings into ONE vector;
        # wrapping each text in its own Content yields one vector per text.
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=[types.Content(parts=[types.Part(text=text)]) for text in batch],
            config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSIONS),
        )

        embeddings = response.embeddings
        if embeddings is None or len(embeddings) != len(batch):
            logger.error("[Chunk Embed] Embedding count mismatch for batch starting at %d", start)
            raise RuntimeError(
                f"Expected {len(batch)} embeddings, got {None if embeddings is None else len(embeddings)}"
            )
        for embedding in embeddings:
            if embedding.values is None or len(embedding.values) != EMBEDDING_DIMENSIONS:
                logger.error("[Chunk Embed] Embedding has wrong shape for batch starting at %d", start)
                raise RuntimeError(f"Expected {EMBEDDING_DIMENSIONS}-dimension embedding")
            vectors.append(embedding.values)
            # logger.info(f"[Chunk Embed] Chunks {start}/{len(texts)} embedded")
            
        if (len(texts) > BATCH_SIZE): 
            sleep(SLEEP_TIME)
        
    return vectors
