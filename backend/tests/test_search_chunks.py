"""Chunks of the index (plan M5 rest decision 15): the cut the measurement used."""

import random

import pytest

from app.modules.search import chunks
from scripts.embedding_eval import dataset


def test_a_long_text_is_cut_at_paragraphs_with_a_carried_tail() -> None:
    text = "\n\n".join(f"Absatz {i}: " + "Wort " * 60 for i in range(40))
    found = chunks.split(text)
    assert len(found) > 1
    assert all(len(chunk) <= chunks.CHUNK_CHARS for chunk in found)
    for before, after in zip(found, found[1:], strict=False):
        carried = after.split("\n\n", 1)[0]
        assert 0 < len(carried) <= chunks.OVERLAP
        assert before.endswith(carried)


def test_a_heading_starts_a_block_and_a_word_beyond_the_limit_is_cut() -> None:
    assert chunks.split("Text\n# Kopf\nmehr") == ["Text\n\n# Kopf\nmehr"]
    found = chunks.split("y" * 9_000)
    assert all(len(chunk) <= chunks.CHUNK_CHARS for chunk in found)


def test_nothing_gives_no_chunk() -> None:
    assert chunks.split("") == []
    assert chunks.split(" \n\n \n") == []


@pytest.mark.parametrize("seed", range(20))
def test_the_cut_is_the_measured_one(seed: int) -> None:
    """Task 10 measured with `scripts/embedding_eval/dataset.split`; the index cuts alike."""
    rng = random.Random(seed)
    words = ["Urlaub", "Antrag.", "Server", "#", "\n", "\n\n", "x" * 300, "Frage?", "## Kopf\n"]
    text = " ".join(rng.choice(words) for _ in range(rng.randint(0, 3_000)))
    assert chunks.split(text) == dataset.split(text)


def test_a_source_text_leads_with_its_title() -> None:
    assert chunks.source_text("Urlaub", "Text") == "# Urlaub\n\nText"
    assert chunks.source_text("Urlaub", "") == "# Urlaub"
