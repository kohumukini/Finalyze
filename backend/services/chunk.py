import re

from ..core.config import PROSE_MAX_CHUNK_SIZE, OVERLAP_SIZE


#region Chunker Logic
def _backtrack_to_word_boundary(text, start, min_start):
    while start > min_start and start < len(text) and not re.match(r"\s", text[start - 1]):
        start -= 1
    return start

SECTION_PART = re.compile(r"(?m)(?=^#\s*PART\s+[IVX]+\b)")
REAL_HEADER = re.compile(r"(PART [IXV]+|Item \d+[A-C]?)\b")

def chunk_doc(text):
    chunks = []
    start = 0

    sentence_pattern = r'[.!?]["\']?(?=\s|$)'

    while start < len(text):
        if len(text) - start <= PROSE_MAX_CHUNK_SIZE:
            chunks.append(text[start:].strip())
            break

        end = start + PROSE_MAX_CHUNK_SIZE
        chunk = text[start:end]
        sentence_ends = list(re.finditer(sentence_pattern, chunk))

        if sentence_ends:
            split_index = start + sentence_ends[-1].end()
            overlap_start = start + sentence_ends[-2].end() if len(sentence_ends) >= 2 else split_index
            overlap_length = split_index - overlap_start

            if overlap_length > OVERLAP_SIZE:
                desired_start = split_index - OVERLAP_SIZE
                desired_start = max(desired_start, overlap_start)
                overlap_start = _backtrack_to_word_boundary(text, desired_start, overlap_start)

            chunks.append(text[start:split_index].strip())
            start = overlap_start
        else:
            chunks.append(text[start:end].strip())
            start = end
    return chunks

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

def split_tables(
    text: str, 
    breadcrumb: str,
    target_chars: int,
    max_chars: int,
    intro_txt: str = ""
) -> list[str]: 
    lines = [stripped for line in text.splitlines() if (stripped := line.strip())]
    if not lines: 
        return []
    
    table_chunks = []
    current_lines = []
    
    header_lines = "\n".join(lines[:2])
    body_lines = lines[2:]
    
    current_prefix = _build_table_prefix(header_lines, intro_txt, part_num=1)
    current_len = len(current_prefix)
    
    for idx, line in enumerate(body_lines): 
        row_cost = len(line) + 1
        if current_len + row_cost <= target_chars: 
            current_lines.append(line)
            current_len += row_cost
        else: 
            remaining_chars = sum(len(r) + 1 for r in body_lines[idx:])
            
            if current_len + remaining_chars <= max_chars: 
                current_lines.extend(body_lines[idx:])
                break
            
            table_chunks.append(
                _format_table_slice(
                    current_prefix, 
                    breadcrumb, 
                    current_lines
                )
            )
            current_prefix = _build_table_prefix(header_lines, intro_txt, len(table_chunks) + 1)
            current_lines = [line]
            current_len = len(current_prefix)
            
    if current_lines: 
        current_prefix = _build_table_prefix(header_lines, intro_txt, len(table_chunks) + 1)
        table_chunks.append(
            _format_table_slice(current_prefix, breadcrumb, current_lines)
        )
        
    return table_chunks

def chunk_section(text: str) -> list[str]: 
    blocks = text.split("\n\n")
    out = []
    
    buffer = ""
    current_part = ""
    current_item = ""
    
    is_first = True
    
    i = 0
    
    while i < len(blocks): 
        block = blocks[i].strip()
        if not block:   
            i += 1
            continue
        
        match = re.match(REAL_HEADER, block)
        if match: 
            if "reserved" in block.lower(): 
                buffer += f"\n\n{block}"
                i += 1
                continue
            
            if "PART" in block: 
                current_part = match.group(0)
            else: 
                current_item = match.group(0)
            


def chunk_document(text: str) -> list[str]: 
    chunks = []
    sections = re.split(SECTION_PART, text)[1:4]
    for section in sections: 
        section_chunks = chunk_section(section)
        chunks.extend(section_chunks)
        
    return chunks
#endregion

#region Clean Markdown Logic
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
        is_item = block.lstrip().startswith("- ")
        if is_plain and not is_item and (_is_open(previous) or _is_open(block) or _starts_continuation(block)): 
            glue = "" if previous.endswith((" ", "“")) or _starts_continuation(block) else " "
            out[-1] = previous + glue + block
        else: 
            out.append(block)
    return out

def clean_markdown(text: str) -> str:
    blocks = re.split(BLOCK_SPLIT, text.strip("\n"))
    blocks = join_blocks(demote_headers(fix_lists(drop_noise(blocks))))
    text = blocks[0] if blocks else ""
    for previous, block in zip(blocks, blocks[1:]):
        tight = previous.lstrip().startswith("- ") and block.lstrip().startswith("- ")
        text += ("\n" if tight else "\n\n") + block
    text = ESCAPED.sub(r"\1", text).replace("\xa0", " ")
    text = re.sub(r"(?<=\w) ' (?=s\b)", "'", text)
    return re.sub(r"(?<=[^\s|]) {2,}", " ", text).strip()
#endregion