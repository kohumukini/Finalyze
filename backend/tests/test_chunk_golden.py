import pytest

from pathlib import Path

from backend.services.chunk import PART_EXTRACT, chunk_document, chunk_section, clean_markdown

CASES_DIR = Path(__file__).resolve().parent / "chunk_cases"

input_files = sorted(CASES_DIR.glob("*.in.md"))

assert input_files, f"No .in.md cases found in {CASES_DIR}"


@pytest.mark.parametrize("input_path", input_files, ids=lambda p: p.name.removesuffix(".in.md"))
def test_markdown_golden_master(input_path: Path):
    output_path = input_path.with_name(input_path.name.replace(".in.md", ".out.md"))
    real_output_path = input_path.with_name(input_path.name.replace(".in.md", ".real_out.md"))
    if not output_path.stat().st_size:
        pytest.skip("no expected output")

    cleaned = clean_markdown(input_path.read_text(encoding="utf-8"))
    # chunk_document only reads PART sections; excerpts without one go to chunk_section
    chunker = chunk_document if PART_EXTRACT.search(cleaned) else chunk_section
    actual = chunker(cleaned)
    expected = output_path.read_text(encoding="utf-8").split("\n\n=== CHUNK BREAK ===\n\n")
    
    with open(real_output_path, "w", encoding="utf-8") as f: 
        f.write("\n\n=== CHUNK BREAK ===\n\n".join(actual))
    
    print("Actual:")
    print("\n\n===Chunk Break ===\n\n".join(actual))
    print("Expected:")
    print("\n\n===Chunk Break ===\n\n".join(expected))

    assert actual == expected
