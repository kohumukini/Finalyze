import re
import pytest

from pathlib import Path

from backend.services.chunk import clean_markdown, chunk_doc, split_tables, chunk_section
from backend.core.config import PROSE_MAX_CHUNK_SIZE

# FILES = sorted(Path(__file__).parent.glob("fixtures/*.md"))

# @pytest.mark.skipif(not FILES, reason = "run seed.py first")
# @pytest.mark.parametrize("path", FILES, ids = lambda p: p.stem)
# def test_chunker(path): 
#     raw = path.read_text(encoding = "utf-8")
#     cleaned = clean_markdown(raw)
#     output = chunk_doc(cleaned)
    
#     average_length = sum(len(text) for text in output) / len(output)
#     longest_chunk = max(output, key=len)
#     smallest_chunk = min(output, key=len)
    
#     print(average_length)
#     print(len(longest_chunk))
#     print(len(smallest_chunk))
    
#     assert len(longest_chunk) <= PROSE_MAX_CHUNK_SIZE, longest_chunk
#     assert len(smallest_chunk) >= 50, smallest_chunk
    
#region Testing Data - Split Tables Function
BREADCRUMB = "[PART III | ITEM 7]"
TARGET_CHARS = 1000
MAX_CHARS = 1300    
SMALL_TABLE = (
    "| Year | Revenue |\n"
    "| --- | --- |\n"
    "| 2025 | $300 |\n"
    "| 2026 | $200 |\n"
)

INTRO_TEXT = "The following graph provides information concerning average sales per warehouse over a 10-year period."

LARGE_TABLE = """
| Average Sales Per Warehouse* |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (Sales In Millions) |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Year Opened | # of Whses |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2025 | 24 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 192 |
| 2024 | 29 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 170 | 192 |  |
| 2023 | 23 |  |  |  |  |  |  |  |  |  |  |  |  |  |  | $ | 151 | 166 |  | 186 |  |
| 2022 | 23 |  |  |  |  |  |  |  |  |  |  |  |  | $ | 150 | 158 |  | 179 |  | 201 |  |
| 2021 | 20 |  |  |  |  |  |  |  |  |  |  | $ | 140 | 158 |  | 172 |  | 187 |  | 210 |  |
| 2020 | 13 |  |  |  |  |  |  |  |  | $ | 132 | 152 |  | 184 |  | 193 |  | 215 |  | 240 |  |
| 2019 | 20 |  |  |  |  |  |  | $ | 129 | 138 |  | 172 |  | 208 |  | 216 |  | 226 |  | 242 |  |
| 2018 | 21 |  |  |  |  | $ | 116 | 119 |  | 141 |  | 172 |  | 202 |  | 214 |  | 231 |  | 245 |  |
| 2017 | 26 |  |  | $ | 121 | 142 |  | 158 |  | 176 |  | 206 |  | 237 |  | 247 |  | 262 |  | 277 |  |
| 2016 & Before | 715 | $ | 159 | 165 |  | 179 |  | 186 |  | 197 |  | 223 |  | 254 |  | 263 |  | 274 |  | 287 |  |
| Totals | 914 | $ | 159 | $ | 163 | $ | 176 | $ | 182 | $ | 192 | $ | 217 | $ | 245 | $ | 252 | $ | 260 | $ | 272 |
|  |  | 2016 |  | 2017 |  | 2018 |  | 2019 |  | 2020 |  | 2021 |  | 2022 |  | 2023 |  | 2024 |  | 2025 |  |
|  |  | Fiscal Year |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| *First year sales annualized. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| 2017 and 2023 were 53-week fiscal years but have been normalized for purposes of comparability. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
"""

#endregion
    
def test_table_splitter(): 
    result = split_tables(LARGE_TABLE, BREADCRUMB, TARGET_CHARS, MAX_CHARS, INTRO_TEXT)
    joined_output = "\n".join(result)
    original_lines = [stripped for line in LARGE_TABLE.splitlines() if (stripped := line.strip())]
    missing = [line for line in original_lines if line not in joined_output]
    
    assert isinstance(result, list)
    assert all("Average Sales" in s for s in result)
    assert all(INTRO_TEXT in s for s in result)
    assert all(s.startswith(BREADCRUMB) for s in result)
    assert not missing, f"Lost lines during split: {missing}"
    assert all(len(s) <= MAX_CHARS for s in result)

#region Testing Data - Section Chunker
ALLOWED_PARTS = ("I", "II", "III")
MAX_ITEM = 14

def _build_tag_pattern(parts: tuple[str, ...], max_item: int) -> re.Pattern[str]: 
    part_group = "|".join(re.escape(p) for p in parts)
    item_nums = "|".join(str(n) for n in range(1, max_item + 1))
    
    return re.compile(rf"\A\[PART (?:{part_group}) \| Item (?:{item_nums})[A-Z]?\]")

#endregion
    
def test_section_chunker(): 
    pattern = _build_tag_pattern(ALLOWED_PARTS, MAX_ITEM)
    result = chunk_section("")
    
    assert isinstance(result, list)
    assert "[PART I | Item 1]" in result[0]