"""Look at chunker output across the fixture filings (exploration, not a test).

python -m backend.tests.inspect_chunks              # stats for all 15 filings
python -m backend.tests.inspect_chunks Costco 5     # 5 smallest chunks, with context, for matching files
Also writes fixtures/chunked/<file>.md with chunk markers inline; open it in the editor to browse.
"""
import re
import sys
from pathlib import Path

from backend.services.chunk import clean_markdown, chunk_document

FIXTURES = Path(__file__).parent / "fixtures"
OUT = FIXTURES / "chunked"
pattern = sys.argv[1] if len(sys.argv) > 1 else ""
show = int(sys.argv[2]) if len(sys.argv) > 2 else 0


def body(chunk):
    """Chunk without its [PART | Item] label line, which is not in the source text."""
    return re.sub(r"^\*\*\[[^\]\n]*\]\*\*\n\n", "", chunk)


def locate(text, chunks):
    """Start offset of each chunk in text (chunks are stripped substrings, in order)."""
    pos, starts = 0, []
    for c in chunks:
        i = text.find(body(c), max(pos - 200, 0))  # chunks overlap, so search a bit behind
        starts.append(i)
        pos = i if i >= 0 else pos
    return starts


def heading_before(text, offset):
    found = re.findall(r"^#{1,6} .*$", text[:offset], re.M)
    return found[-1] if found else "(none)"


OUT.mkdir(exist_ok=True)
for path in sorted(FIXTURES.glob(f"*{pattern}*.md" if pattern else "*.md")):
    text = clean_markdown(path.read_text(encoding="utf-8"))
    chunks = chunk_document(text)
    starts = locate(text, chunks)
    sizes = [len(c) for c in chunks]
    tables = [c for c in chunks if "\n|" in c or c.startswith("|")]
    # headless: the chunk's first table line is a data row, not a header followed by | --- |
    headless = [c for c in tables if not re.match(r"[^\n]*\n\| ---", body(c)[body(c).find("|"):])]
    print(f"{path.stem[:32]:32} chunks={len(chunks):4} avg={sum(sizes)//len(sizes):5} "
          f"min={min(sizes):4} <200={sum(s < 200 for s in sizes):3} "
          f"table={len(tables):3} table-without-header={len(headless):3}")

    (OUT / path.name).write_text("".join(
        f"\n\n===== chunk {i} | {len(c)} chars | offset {s} =====\n\n{c}" for i, (c, s) in enumerate(zip(chunks, starts))
    ), encoding="utf-8")

    for i in sorted(range(len(chunks)), key=sizes.__getitem__)[:show]:
        c, s = chunks[i], starts[i]
        end = s + len(body(c)) if s >= 0 else -1
        print(f"\n  --- chunk {i}/{len(chunks)}  {len(c)} chars  offset {s}  under: {heading_before(text, s)[:70]}")
        print(f"  BEFORE: {text[max(s - 150, 0):s]!r}" if s >= 0 else "  (not found verbatim)")
        print(f"  CHUNK:  {c!r}")
        print(f"  AFTER:  {text[end:end + 300]!r}" if s >= 0 else "")
