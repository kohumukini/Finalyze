import pytest

from pathlib import Path

from backend.services.chunk import clean_markdown, chunk_doc
from backend.core.config import PROSE_MAX_CHUNK_SIZE

FILES = sorted(Path(__file__).parent.glob("fixtures/*.md"))

@pytest.mark.skipif(not FILES, reason = "run seed.py first")
@pytest.mark.parametrize("path", FILES, ids = lambda p: p.stem)
def test_chunker(path): 
    raw = path.read_text(encoding = "utf-8")
    cleaned = clean_markdown(raw)
    output = chunk_doc(cleaned)
    
    average_length = sum(len(text) for text in output) / len(output)
    longest_chunk = max(output, key=len)
    smallest_chunk = min(output, key=len)
    
    print(average_length)
    print(len(longest_chunk))
    print(len(smallest_chunk))
    
    assert len(longest_chunk) <= PROSE_MAX_CHUNK_SIZE, longest_chunk
    assert len(smallest_chunk) >= 50, smallest_chunk
    
