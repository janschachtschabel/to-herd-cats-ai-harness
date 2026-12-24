"""The real model, only where `HERD_TEST_EMBEDDING_MODEL_DIR` names a directory that
`python -m app.stack fetch-embedding-model` filled (skipped otherwise; the build
environment reaches no huggingface.co). The model card's example: the ONNX export must
give what the card's PyTorch run gives, within rounding."""

import os
from importlib import import_module
from pathlib import Path

import pytest

from app.modules.search import embedder, model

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
    assert _dot(query, data) == pytest.approx(0.3272, abs=0.02)
    assert _dot(query, mexico) == pytest.approx(0.0696, abs=0.02)
    # German, as the app's content is: the matching passage wins.
    (frage,) = loaded.embed(["Wie beantrage ich Urlaub?"], query=True)
    urlaub, server = loaded.embed(
        ["Urlaubsanträge stellst du im Personalportal.", "Der Server startet neu."], query=False
    )
    assert _dot(frage, urlaub) > _dot(frage, server)
