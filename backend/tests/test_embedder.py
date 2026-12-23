"""Loading the embedding model (plan M5 rest decision 17): no model is no error."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app.modules.search import embedder, model
from tests.support.fake_embedder import FakeEmbedder, vector


def _directory(tmp_path: Path, **manifest: str) -> Path:
    found = {"model": model.REPOSITORY, "revision": model.REVISION} | manifest
    (tmp_path / model.MANIFEST).write_text(json.dumps(found))
    for name in model.FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("{}")
    return tmp_path


def test_no_directory_no_manifest_no_model(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert embedder.load(None) is None
    assert embedder.load(tmp_path) is None
    assert "search.model_missing" in caplog.text


def test_another_model_or_revision_is_not_loaded(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert embedder.load(_directory(tmp_path, revision="0" * 40)) is None
    assert "search.model_unknown" in caplog.text


def test_a_missing_file_is_no_model(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    directory = _directory(tmp_path)
    (directory / model.ONNX).unlink()
    assert embedder.load(directory) is None
    assert "search.model_incomplete" in caplog.text


def test_without_the_runtime_the_search_stays_full_text(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = embedder.importlib.import_module

    def refuse(name: str) -> object:
        if name == "onnxruntime":
            raise ImportError(name)
        return real(name)

    monkeypatch.setattr(embedder.importlib, "import_module", refuse)
    assert embedder.load(_directory(tmp_path)) is None
    assert "search.runtime_missing" in caplog.text


def test_an_unreadable_model_is_no_model(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    pytest.importorskip("onnxruntime")
    assert embedder.load(_directory(tmp_path)) is None
    assert "search.model_unreadable" in caplog.text


class _Session:
    """Stands in for ONNX Runtime alone: it answers one-hot rows by the first token."""

    def __init__(self, *_: object, **__: object) -> None:
        self.fed: dict[str, Any] = {}

    def get_inputs(self) -> list[SimpleNamespace]:
        return [SimpleNamespace(name="input_ids"), SimpleNamespace(name="attention_mask")]

    def run(self, _: None, feed: dict[str, Any]) -> list[Any]:
        self.fed = feed
        numpy = pytest.importorskip("numpy")
        rows, length = feed["input_ids"].shape
        hidden = numpy.zeros((rows, length, 4), dtype=numpy.float32)
        hidden[:, 0, 1] = 3.0
        return [hidden]


def test_the_real_tokenizer_library_cuts_and_pads(tmp_path: Path) -> None:
    """The tokenizer library itself, not a stand-in: a release that renames its calls
    fails here (1.0 did, and only the real model noticed)."""
    tokenizers = pytest.importorskip("tokenizers")
    directory = _directory(tmp_path)
    vocab = {"<s>": 0, "<pad>": 1, "</s>": 2, "<unk>": 3, "a": 4, "query:": 5}
    (directory / model.TOKENIZER).write_text(
        json.dumps(
            {
                "version": "1.0",
                "truncation": None,
                "padding": None,
                "added_tokens": [],
                "normalizer": None,
                "pre_tokenizer": {"type": "WhitespaceSplit"},
                "post_processor": None,
                "decoder": None,
                "model": {"type": "WordLevel", "vocab": vocab, "unk_token": "<unk>"},
            }
        )
    )
    (directory / model.POOLING).write_text('{"pooling_mode_cls_token": true}')
    session = _Session()
    runtime = SimpleNamespace(
        SessionOptions=SimpleNamespace, InferenceSession=lambda *_, **__: session
    )
    found = embedder.OnnxEmbedder(directory, runtime, tokenizers, pytest.importorskip("numpy"))
    assert found.embed(["a", "a a a"], query=False) == [[0.0, 1.0, 0.0, 0.0]] * 2
    assert session.fed["input_ids"].tolist() == [[4, 1, 1], [4, 4, 4]]
    assert session.fed["attention_mask"].tolist() == [[1, 0, 0], [1, 1, 1]]
    found.embed(["a"], query=True)
    assert session.fed["input_ids"].tolist() == [[5, 4]]
    found.embed(["a " * 2_000], query=False)
    assert session.fed["input_ids"].shape == (1, model.MAX_TOKENS)


def test_the_stand_in_is_deterministic_and_normalised() -> None:
    fake = FakeEmbedder()
    first, second = fake.embed(["Urlaub beantragen", "Urlaub beantragen"], query=False)
    assert first == second == vector("Urlaub beantragen")
    assert abs(sum(v * v for v in first) - 1) < 1e-9
    assert len(first) == model.DIMENSION == fake.dimension
    assert fake.name == model.NAME
