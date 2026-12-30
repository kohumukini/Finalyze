import itertools
import re
from math import ceil

from ..core.config import OVERLAP_SIZE, PROSE_MAX_CHUNK_SIZE, TABLE_HARD_CAP, TABLE_SOFT_CAP

#region Chunker Logic

#region Chunker Helper Functions
def _build_table_prefix(
    header_rows: str, 
    intro_text: str, 
    part_num: int = 1
): 
    parts = []
    if intro_text: 
        parts.append(intro_text)
    if part_num > 1: 
        parts.append(f"*(Continued - Part {part_num})*")
    parts.append(header_rows)
    return "\n\n".join(parts)

def _format_table_slice(
    prefix: str, 
    breadcrumb: str, 
    rows: list[str], 
):    
    table_body = f"{prefix}\n" + "\n".join(rows) if rows else prefix
    return f"{breadcrumb}\n\n{table_body}" if breadcrumb else table_body

def _flush(text: str, breadcrumb: str | None = None) -> str: 
    prefix = f"{breadcrumb}\n\n" if breadcrumb else ""
    return f"{prefix}{text}"

def _snap(text: str, position: int, floor: int) -> int:
    """Move a position back to the nearest word boundary.

    Args:
        text (str): Text being split.
        position (int): Index to start searching back from.
        floor (int): Index the search stops at.

    Returns:
        int: Boundary index above floor, or position unchanged if there is none.
    """
    boundary = _backtrack_to_word_boundary(text, position, floor)
    return boundary if boundary > floor else position

def _split_text(text: str, budget: int, overlap: int) -> list[str]:
    """Split oversized prose into similar-sized, overlapping pieces.

    Cuts fall between words, unless a word is too long to allow it.

    Args:
        text (str): Prose to split. Callers only pass text longer than budget.
        budget (int): Maximum characters per piece, excluding the breadcrumb.
        overlap (int): Target number of characters shared by neighboring
            pieces. Must be much smaller than budget.

    Returns:
        list[str]: Pieces in document order, without breadcrumbs.
    """
    pieces, start = [], 0

    while (remaining := len(text) - start) > budget:
        parts = ceil((remaining - overlap) / (budget - overlap))
        size = ceil((remaining + (parts - 1) * overlap) / parts)

        stop = _snap(text, start + size, start + overlap)
        pieces.append(text[start:stop].strip())
        start = _snap(text, stop - overlap, max(start, stop - 2 * overlap))

    pieces.append(text[start:].strip())
    return pieces

TABLE_SEPARATOR_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")

def _is_table(text: str) -> bool:
    """Helper function to determine if a block is tabular or prose

    Args:
        text (str): Block of text to validate

    Returns:
        bool: True if block is a table, otherwise false
    """
    lines = [s for line in text.splitlines() if (s := line.strip())]
    is_table = (
        len(lines) >= 2
        and bool(TABLE_SEPARATOR_RE.match(lines[1]))
        and all(s.startswith("|") for s in lines)
    )
    
    return is_table

def _is_heading(block: str) -> bool:
    """A single line that titles the text after it: markdown, fully bold, or a short plain title."""
    if "\n" in block:
        return False
    
    if block.startswith("#") or (block.startswith("**") and block.endswith("**") and block.count("**") == 2):
        return True
    return (
        len(block) <= 100
        and block[:1].isupper()
        and block[-1] not in ".!?:;,|"
        and (not re.search(r"\d", block) or bool(NOTE_TITLE.match(block)))
    )

def _pop_headings(buffer: str) -> tuple[str, str]:
    """Split the trailing headings off a buffer, returning (rest, headings)."""
    parts = buffer.split("\n\n") if buffer else []
    i = len(parts)
    while i and _is_heading(parts[i - 1]):
        i -= 1
    return "\n\n".join(parts[:i]), "\n\n".join(parts[i:])

def _pop_table_intro(buffer: str) -> tuple[str, str]:
    """Split off what introduces a table: its titles, then a lead-in ("...as follows:") or unit line."""
    rest, _, last = buffer.rpartition("\n\n")
    lead_in = last if last.endswith(":") or UNIT_LINE.fullmatch(last) else ""
    rest, headings = _pop_headings(rest if lead_in else buffer)
    return rest, "\n\n".join(filter(None, (headings, lead_in)))

def _is_table_footer(block: str) -> bool:
    """A numbered footnote, or a short line, directly after a table."""
    if FOOTNOTE.match(block):
        return True
    return (
        len(block) <= 200
        and not block.endswith(":")
        and not block.startswith("<u>")
        and not _is_heading(block)
        and not ITALIC_TITLE.fullmatch(block)
    )
#endregion

def _backtrack_to_word_boundary(text, start, min_start):
    while start > min_start and start < len(text) and not re.match(r"\s", text[start - 1]):
        start -= 1
    return start

SECTION_PART = re.compile(r"(?m)(?=^#\s*PART\s+[IVX]+\b)")
PART_EXTRACT = re.compile(r"(?m)^#\s*(PART\s+[IVX]+)\b")
UNIT_LINE = re.compile(r"\([^\n]{1,100}\)") # "(In millions)", between a title and its table
FOOTNOTE = re.compile(r"\(\d{1,2}\)")
ITALIC_TITLE = re.compile(r"\*[^*\n]*[^*\n.]\*") # an italic footer is a sentence, so it ends in a period
NOTE_TITLE = re.compile(r"Note \d+\s*[—–-]")
ITEMS_RE = re.compile(r"^#{1,6} (Item\s+\d+[A-C]?)\b")

def split_tables(text, breadcrumb, soft_cap, hard_cap, intro_txt=""):
    lines = [s for line in text.splitlines() if (s := line.strip())]
    
    if not lines:
        return []
    
    header, rows = "\n".join(lines[:2]), lines[2:]
    chunks, cur = [], []
    prefix = _build_table_prefix(header, intro_txt, 1)
    cur_len = len(prefix)
    remaining = sum(len(r) + 1 for r in rows) 
    
    for row in rows:
        cost = len(row) + 1
        
        if cur and cur_len + cost > soft_cap and cur_len + remaining > hard_cap:
            chunks.append(_format_table_slice(prefix, breadcrumb, cur))
            prefix = _build_table_prefix(header, intro_txt, len(chunks) + 1)
            cur, cur_len = [], len(prefix)
            
        cur.append(row)
        cur_len += cost
        remaining -= cost
        
    if cur or not chunks:
        chunks.append(_format_table_slice(prefix, breadcrumb, cur))
        
    return chunks


def chunk_section(text: str, current_part: str = "") -> list[str]:
    """Split large text sections into pieces

    Args:
        text (str): Prose to split. Called for large sections of text
        current_part (str): Part number inherited from calling function. Used in breadcrumb
        
    Returns:
        list[str]: Document chunks in document order
    """
    
    chunks = []
    blocks = text.split("\n\n")
    
    current_item = ""
    buffer = ""
    after_table = False
    breadcrumb = f"**[{current_part}]**" if current_part else ""
    
    for block in blocks: 
        block = block.strip()
        
        if not block: 
            continue
        
        item = ITEMS_RE.match(block)
        
        if item: 
            if buffer and current_item: 
                chunks.append(_flush(buffer, breadcrumb))
                buffer = ""
                
            current_item = item.group(1)

            
        breadcrumb_parts = [p for p in (current_part, current_item) if p]
        breadcrumb = f"**[{" | ".join(breadcrumb_parts)}]**" if breadcrumb_parts else ""
        
        is_table = _is_table(block)
        
        budget = PROSE_MAX_CHUNK_SIZE - len(breadcrumb) - 2
        
        if is_table: 
            rest, intro_txt = _pop_table_intro(buffer)
            if rest: 
                chunks.append(_flush(rest, breadcrumb))
            buffer = ""
                
            label_len = len(breadcrumb) + 2
            table_chunks = split_tables(
                block, breadcrumb, TABLE_SOFT_CAP - label_len, TABLE_HARD_CAP - label_len, intro_txt
            )
            chunks.extend(table_chunks)
            after_table = True
            continue
        
        # footers stay with the table above them, as long as they fit
        if after_table and _is_table_footer(block) and len(chunks[-1]) + len(block) + 2 <= TABLE_HARD_CAP:
            chunks[-1] += f"\n\n{block}"
            continue
        after_table = False
        
        # a heading must not end a prose chunk, so it moves on with the block it introduces
        if buffer and len(buffer) + len(block) + 2 > budget: 
            buffer, headings = _pop_headings(buffer)
            if headings:
                block = f"{headings}\n\n{block}"
        
        if len(block) > budget: 
            if buffer:
                chunks.append(_flush(buffer, breadcrumb))
            split_block = _split_text(block, budget, OVERLAP_SIZE)
            for b in split_block: 
                chunks.append(_flush(b, breadcrumb))
            buffer = ""
            continue
        
        if buffer and len(buffer) + len(block) + 2 > budget: 
            chunks.append(_flush(buffer, breadcrumb))
            buffer = ""
            
        buffer = f"{buffer}\n\n{block}" if buffer else block
        
    if buffer: 
        chunks.append(_flush(buffer, breadcrumb))
    
    return chunks

def chunk_document(text: str) -> list[str]: 
    chunks = []
    sections = re.split(SECTION_PART, text)[1:4]
    for section in sections: 
        part = PART_EXTRACT.search(section)
        assert part is not None
        section_chunks = chunk_section(section, part.group(1))
        chunks.extend(section_chunks)
        
    # if empty, error will be raised at ingestion level
    return chunks
#endregion

#region Clean Markdown Logic
REAL_HEADER = re.compile(r"(PART [IXV]+|Item \d+[A-C]?)\b")
BLOCK_SPLIT = re.compile(r"\n\s*\n")
APPLE_FOOTER = re.compile(r"Apple Inc\\?\. \| \d{4} Form 10\\?-K \| \d+")
IMAGES = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
TOC = re.compile(r"<u>Table +of +Contents</u>")
HEADER = re.compile(r"#{1,6}[ \t]+(.*)")
CONTINUE = re.compile(r"[ a-z,.;:)\]®™”’\\]") # To denote that the sentence hasn't ended
ESCAPED = re.compile(r"\\([^\w\s])") # For the escaped characters 
BULLET = re.compile(r"(\*\*)?\s*([■•])\s*(?(1)\*\*)\s*") # glyph; closing ** only if it was opened
BULLET_GLYPHS = {
    "■": "- ",
    "•": "    - "
}

def drop_noise(blocks: list[str]) -> list[str]: 
    valid_blocks = []
    for i, block in enumerate(blocks): 
        text = block.strip()
        previous = blocks[i - 1].strip() if i else ""
        nxt = blocks[i + 1].strip() if i + 1 < len(blocks) else ""
        
        # If our text is a footer or an image, skip it
        if TOC.fullmatch(text) or IMAGES.fullmatch(text) or APPLE_FOOTER.fullmatch(text): 
            continue
        if re.fullmatch(r"\d{1,3}$", text) and TOC.fullmatch(nxt) and previous.endswith("."): 
            continue
        if block.startswith("\\#"): 
            block = block.replace("\\# ", "")
        valid_blocks.append(block)
    return valid_blocks

def _is_open(text: str) -> bool: 
    return text.endswith((" ", "“")) 

def _starts_continuation(text: str) -> bool: 
    text = text.replace("\\", "")
    return bool(CONTINUE.match(text))

def fix_lists(blocks: list[str]) -> list[str]:
    valid_blocks = []
    skip = False
    for i, block in enumerate(blocks):
        if skip: # already merged into the previous bullet
            skip = False
            continue
        text = block.strip()
        nxt = blocks[i + 1].strip() if i + 1 < len(blocks) else ""

        bullet = BULLET.match(text)
        if not bullet:
            valid_blocks.append(block)
            continue

        label = text[bullet.end():]
        if not label: # bare glyph: its label is the next block
            match = HEADER.fullmatch(nxt)
            label = f"**{match.group(1).strip()}**" if match else nxt
            skip = True

        valid_blocks.append(BULLET_GLYPHS[bullet.group(2)] + label)

    return valid_blocks

# def fix_tables(blocks: list[str]) -> list[str]: 
#     out = []
    
#     for block in blocks: 
#         if not block.startswith("|"): 
#             out.append(block)
#             continue
        
#         rows = [[cell.strip() for cell in line.split("|")[1:-1]] for line in block.splitlines()]
#         header = rows[0]
        
#         if header[0]: 
#             out.append(block)
#             continue
        
#         starts = [0] + [i for i in range(1, len(header)) if header[i]]
#         ends = starts[1:] + [len(header)]
#         groups = list(zip(starts, ends))
        
#         new_lines = []
#         for row in rows: 
#             if all(cell == "---" for cell in row): 
#                 new_row = ["---"] * len(groups)
#             else: 
#                 new_row = ["".join(row[start:end]) for start,end in groups]
            
#             new_lines.append("| " + " | ".join(new_row) + " |")
#         out.append("\n".join(new_lines))
        
#     return out

def demote_headers(blocks: list[str]) -> list[str]: 
    kept = []
    for i, block in enumerate(blocks): 
        m = HEADER.fullmatch(block)
        if not m: 
            kept.append(block)
            continue
        text = m.group(1).strip()
        previous = blocks[i - 1] if i else ""
        nxt = blocks[i + 1] if i + 1 < len(blocks) else ""
        
        if REAL_HEADER.match(text) and not _is_open(previous) and not _starts_continuation(nxt): 
            kept.append(f"# {text}" if text.startswith("PART") else block)
        elif _is_open(previous): 
            kept.append(f"**{text}**" + (" " if nxt[:1].isalnum() else ""))
        else: 
            kept.append(text)
    return kept

def join_blocks(blocks: list[str]) -> list[str]: 
    out = []
    for block in blocks: 
        previous = out[-1] if out else ""
        is_plain = previous and not previous.startswith(("#", "|"))
        block_is_plain = block and not block.startswith(("#", "|"))
        is_item = block.lstrip().startswith("- ")
        if is_plain and block_is_plain and not is_item and (_is_open(previous) or _starts_continuation(block)): 
            glue = "" if previous.endswith((" ", "“")) or _starts_continuation(block) else " "
            out[-1] = previous + glue + block
        else: 
            out.append(block)
    return out

def clean_markdown(text: str) -> str:
    blocks = re.split(BLOCK_SPLIT, text.strip("\n"))
    blocks = join_blocks(demote_headers(fix_lists(drop_noise(blocks))))
    text = blocks[0] if blocks else ""
    for previous, block in itertools.pairwise(blocks):
        tight = previous.lstrip().startswith("- ") and block.lstrip().startswith("- ")
        text += ("\n" if tight else "\n\n") + block
    text = ESCAPED.sub(r"\1", text).replace("\xa0", " ")
    text = re.sub(r"(?<=\w) ' (?=s\b)", "'", text)
    return re.sub(r"(?<=[^\s|]) {2,}", " ", text).strip()
#endregion