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


def test_the_arena_is_off_and_the_threads_are_bounded(tmp_path: Path) -> None:
    runtime = pytest.importorskip("onnxruntime")
    options = runtime.SessionOptions()
    seen: list[Any] = []
    stand_in = SimpleNamespace(
        SessionOptions=lambda: options,
        InferenceSession=lambda _path, given, **_: seen.append(given) or _Session(),
    )
    tokenizer = SimpleNamespace(compile=lambda: SimpleNamespace(token_to_id=lambda _: 1))
    tokenizers = SimpleNamespace(
        Tokenizer=SimpleNamespace(from_file=lambda _: tokenizer),
        Truncation=lambda **_: None,
        Padding=lambda **_: None,
    )
    embedder.OnnxEmbedder(_directory(tmp_path), stand_in, tokenizers, None, intra_op=3)
    assert seen == [options]
    assert options.enable_cpu_mem_arena is False  # else the largest batch's memory stays
    assert options.intra_op_num_threads == 3


@pytest.mark.parametrize(
    ("role", "cores", "threads"),
    [
        ("worker", 1, 1), ("worker", 4, 2), ("worker", 16, 8),
        ("api", 1, 1), ("api", 2, 2), ("api", 16, 4),
        ("all", 1, 1), ("all", 4, 2), ("all", 16, 4),
    ],
)  # fmt: skip
def test_indexing_takes_half_the_cores_and_a_query_up_to_four(
    role: str, cores: int, threads: int
) -> None:
    assert embedder.threads(role, cores) == threads


def test_a_containers_quota_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(embedder.os, "process_cpu_count", lambda: 16)
    quota = tmp_path / "cpu.max"
    monkeypatch.setattr(embedder, "CPU_MAX", quota)
    assert embedder.cores() == 16
    for text, expected in (("max 100000", 16), ("400000 100000", 4), ("50000 100000", 1)):
        quota.write_text(text + "\n")
        assert embedder.cores() == expected


def test_batches_hold_texts_of_a_like_length() -> None:
    texts = ["a" * n for n in (5, 100, 1, 90, 7)]
    assert embedder.by_length(texts, 2) == [[1, 3], [4, 0], [2]]
    assert embedder.by_length([], 2) == []


def test_a_failed_load_is_tried_again_later_and_a_model_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA11-13: a model fetched after the worker's start is found without a restart."""
    now = [1_000.0]
    monkeypatch.setattr(embedder.time, "monotonic", lambda: now[0])
    answers: list[FakeEmbedder | None] = [None, FakeEmbedder()]
    roles: list[str] = []

    def load(directory: Path | None, *, role: str) -> FakeEmbedder | None:
        roles.append(role)
        return answers.pop(0)

    monkeypatch.setattr(embedder, "load", load)
    embedder.forget()
    settings: Any = SimpleNamespace(model_dir=tmp_path, role="api")
    try:
        assert embedder.loaded(settings) is None
        now[0] += embedder.RETRY_SECONDS - 1
        assert embedder.loaded(settings) is None and len(roles) == 1
        now[0] += 1
        found = embedder.loaded(settings)
        assert found is not None
        now[0] += 10 * embedder.RETRY_SECONDS
        assert embedder.loaded(settings) is found and roles == ["api", "api"]
        assert embedder.loaded(SimpleNamespace(model_dir=None, role="api")) is None  # type: ignore[arg-type]
    finally:
        embedder.forget()
