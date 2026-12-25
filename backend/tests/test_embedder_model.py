"""The real model, only where `HERD_TEST_EMBEDDING_MODEL_DIR` names a directory that
`python -m app.stack fetch-embedding-model` filled (skipped otherwise; the build
environment reaches no huggingface.co). The model card's example: the 8-bit weights
must give nearly what the card's PyTorch run gives with the full ones."""

import os
from importlib import import_module
from pathlib import Path

import pytest

from app.demo.api import Locale
from app.demo.pages import TEXTS
from app.modules.search import chunks, embedder, model
from app.modules.search.hybrid import MIN_SIMILARITY

DIRECTORY = os.environ.get("HERD_TEST_EMBEDDING_MODEL_DIR")
pytestmark = pytest.mark.skipif(not DIRECTORY, reason="HERD_TEST_EMBEDDING_MODEL_DIR not set")


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_the_model_card_example() -> None:
    directory = Path(str(DIRECTORY))
    # Built directly first: `load` hides why a model does not load behind its code.
    embedder.OnnxEmbedder(
        directory, *(import_module(name) for name in ("onnxruntime", "tokenizers", "numpy"))
    )
    loaded = embedder.load(directory)
    assert loaded is not None
    assert loaded.name == model.NAME and loaded.dimension == model.DIMENSION
    (query,) = loaded.embed(["what is snowflake?"], query=True)
    data, mexico = loaded.embed(["The Data Cloud!", "Mexico City of Course!"], query=False)
    assert len(query) == model.DIMENSION
    assert _dot(query, data) == pytest.approx(0.3272, abs=0.06)
    assert _dot(query, mexico) == pytest.approx(0.0696, abs=0.06)
    # German, as the app's content is: the matching passage wins.
    (frage,) = loaded.embed(["Wie beantrage ich Urlaub?"], query=True)
    urlaub, server = loaded.embed(
        ["Urlaubsanträge stellst du im Personalportal.", "Der Server startet neu."], query=False
    )
    assert _dot(frage, urlaub) > _dot(frage, server)


@pytest.mark.parametrize("locale", ["de", "en"])
def test_the_demos_question_finds_its_page_and_its_file(locale: Locale) -> None:
    """What the demo offers to search for by meaning (Task 13): cut as the index cuts it,
    the leave page and the text file lie above the floor of a person's search."""
    loaded = embedder.load(Path(str(DIRECTORY)))
    assert loaded is not None
    texts = TEXTS[locale]
    (question,) = loaded.embed([texts.question], query=True)
    for title, body in ((texts.leave_title, texts.leave), (texts.note_name, texts.note)):
        pieces = chunks.split(chunks.source_text(title, body))
        alike = max(_dot(question, v) for v in loaded.embed(pieces, query=False))
        assert alike >= MIN_SIMILARITY, (title, round(alike, 3))
