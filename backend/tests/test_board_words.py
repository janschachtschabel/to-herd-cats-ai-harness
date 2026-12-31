"""The words of a board's items are cleaned the same way here and in the browser, which
knows its own words by it when they come back (`canvas/items.ts`, `fitting`)."""

import json
from pathlib import Path

import pytest

from app.modules.boards.item_models import ItemKind
from app.modules.boards.item_schemas import fitting

SAMPLES = Path(__file__).parents[2] / "frontend/src/features/boards/canvas/words.samples.json"


@pytest.mark.parametrize("sample", json.loads(SAMPLES.read_text(encoding="utf-8")))
def test_words_are_kept_as_the_browser_expects(sample: dict[str, str]) -> None:
    assert fitting(ItemKind.NOTE, sample["raw"]) == sample["lines"]
    assert fitting(ItemKind.FRAME, sample["raw"]) == sample["line"]
