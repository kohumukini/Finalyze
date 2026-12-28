import pytest

from backend.core.schema import Source
from backend.services import response_generator

SOURCES = [Source(id=i, document_name="COST.md", excerpt="x") for i in (1, 56)]


@pytest.mark.parametrize(("answer", "expected", "cited"), [
    ("Two items [1, 56].", "Two items [1, 56].", [1, 56]),
    ("Two items [1†L1-L9][56†L1-L9].", "Two items [1][56].", [1, 56]),  # the model's built-in style
    ("Two items [1, 99].", "Two items [1].", [1]),                      # one label not retrieved
    ("Two items [99] here [99†L3].", "Two items here.", []),            # none retrieved
    ("Two items [source†L1].", "Two items.", []),
    ("See [Item 7] and [the filing](x).", "See [Item 7] and [the filing](x).", []),
])
def test_only_retrieved_citations_reach_the_user(monkeypatch, answer, expected, cited):
    monkeypatch.setattr(response_generator, "generate_llm_response", lambda messages: answer)

    response = response_generator.generate_response(SOURCES, [], "How many?", "How many items are in Part I?")

    assert response == expected
    assert [s.id for s in response_generator.cited_sources(response, SOURCES)] == cited


def test_model_sees_typed_and_rewritten_question(monkeypatch):
    sent = []
    monkeypatch.setattr(response_generator, "generate_llm_response", lambda messages: sent.extend(messages) or "ok")

    response_generator.generate_response(SOURCES, [], "can you answer that?", "How many warehouses are there?")

    assert sent[-1]["content"].endswith("Question: can you answer that?\nMeaning: How many warehouses are there?")
