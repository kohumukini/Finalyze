import re
import pytest
from pathlib import Path

from backend.services.chunk import clean_markdown, join_blocks, ESCAPED, IMAGES, APPLE_FOOTER

FILES = sorted(Path(__file__).parent.glob("fixtures/*.md"))

@pytest.mark.skipif(not FILES, reason = "run seed.py first")
@pytest.mark.parametrize("path", FILES, ids = lambda p: p.stem)
def test_full_filing(path): 
    raw = path.read_text(encoding="utf-8")
    
    out = clean_markdown(raw)
    
    assert "<u>Table of Contents</u>" not in out
    assert "![" not in out
    assert not re.search(r"\\[^\w\s]", out)
    assert clean_markdown(out) == out # stable
    
    # out_re_clean = set(clean_markdown(out).splitlines())
    # out_clean = set(out.splitlines())
    
    # missing_1 = out_clean - out_re_clean
    # missing_2 = out_re_clean - out_clean
    
    # print("=== MISSING: OUT ===")
    # print(missing_1)
    # print()
    # print("=== MISSING: OUT RE-CLEAN ===")
    # print(missing_2)
    # print()
    
    # what a correct cleaner should keep: raw minus images, minus escapes
    fair = ESCAPED.sub(r"\1", APPLE_FOOTER.sub("", IMAGES.sub("", raw))).replace("\xa0", " ")
    numbers = lambda s: set(re.findall(r"\d[\d,.]*\d", s))
    assert not numbers(fair) - numbers(out), "lost"
    assert not numbers(out) - numbers(fair), "gained (cells glued together)"
    
    mandatory_items = ["Item 7A", "Item 1", "Item 7", "Item 8", "Item 15"]
    for item in mandatory_items: 
        if re.search(rf"(?m)^#{1,6} {item}\b", raw): 
            assert re.search(rf'(?m)^#{1,6} {item}\b', out), f"Invariant Violation: {item} was not found in the output"
        # else: 
        #     print(f"Item not found in input")
            
#region join_blocks

OPEN_PROSE = "Membership at the end of 2026, 2025, and 2024 was made up of the following (in thousands): "

# no newline right after the quotes: real blocks start at the "|"
TABLE = """|  | 2026 | 2025 | 2024 |
| --- | --- | --- | --- |
| Paid members1 | 84,100 | 81,000 | 76,200 |
| Household cards | 66,300 | 64,200 | 60,600 |
| Total cardholders | 150,400 | 145,200 | 136,800 |"""

def test_join_blocks():
    # a table is never merged into open prose
    assert join_blocks([OPEN_PROSE, TABLE]) == [OPEN_PROSE, TABLE]
    # open prose still merges with the prose after it
    assert join_blocks(["Results for ", "Costco are below."]) == ["Results for Costco are below."]

#endregion