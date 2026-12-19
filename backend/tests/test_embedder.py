"""Loading the embedding model (plan M5 rest decision 17): no model is no error."""

import json
from pathlib import Path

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


def test_the_stand_in_is_deterministic_and_normalised() -> None:
    fake = FakeEmbedder()
    first, second = fake.embed(["Urlaub beantragen", "Urlaub beantragen"], query=False)
    assert first == second == vector("Urlaub beantragen")
    assert abs(sum(v * v for v in first) - 1) < 1e-9
    assert len(first) == model.DIMENSION == fake.dimension
    assert fake.name == model.NAME
