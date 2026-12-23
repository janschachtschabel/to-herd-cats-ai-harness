"""`python -m app.stack fetch-embedding-model` against a stand-in huggingface.co."""

import hashlib
import io
import json
from pathlib import Path

import httpx
import pytest

from app.modules.search import model
from app.stack import fetch_model

ONNX = b"onnx-bytes" * 100
SMALL = {
    model.TOKENIZER: b'{"tokenizer": 1}',
    model.POOLING: b'{"pooling_mode_cls_token": true}',
    "config.json": b"{}",
}


PINS = dict(fetch_model.PINNED)


@pytest.fixture(autouse=True)
def _no_pins(monkeypatch: pytest.MonkeyPatch) -> None:
    """The stand-in's files are not the real ones; a test pins what it means to."""
    monkeypatch.setattr(fetch_model, "PINNED", {})


def test_every_file_of_the_model_is_pinned() -> None:
    assert set(PINS) == set(model.FILES)
    assert all(len(value) == 64 and int(value, 16) for value in PINS.values())


def _blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def _hub(files: dict[str, bytes], *, lie: str | None = None) -> httpx.MockTransport:
    tree_url = f"/api/models/{model.REPOSITORY}/tree/{model.REVISION}"

    def entry(path: str, data: bytes) -> dict[str, object]:
        if path == model.ONNX:
            return {"type": "file", "path": path, "oid": "x", "size": 134,
                    "lfs": {"oid": hashlib.sha256(data).hexdigest(), "size": len(data)}}  # fmt: skip
        return {"type": "file", "path": path, "oid": _blob(data), "size": len(data)}

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.startswith(tree_url):
            folder = path[len(tree_url) :].strip("/")
            listed = [
                entry(p, d) for p, d in files.items() if str(Path(p).parent).strip(".") == folder
            ]
            return httpx.Response(200, json=listed)
        name = path.split(f"/resolve/{model.REVISION}/", 1)[1]
        data = files[name]
        return httpx.Response(200, content=data[:-1] + b"?" if name == lie else data)

    return httpx.MockTransport(handle)


def _run(into: Path, transport: httpx.MockTransport) -> tuple[int, str]:
    out = io.StringIO()
    with httpx.Client(transport=transport, base_url=fetch_model.BASE) as client:
        status = fetch_model.fetch(into, out=out, client=client, print_hashes=True)
    return status, out.getvalue()


def test_the_files_are_fetched_checked_and_named_in_the_manifest(tmp_path: Path) -> None:
    status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 0, said
    assert (tmp_path / model.ONNX).read_bytes() == ONNX
    manifest = json.loads((tmp_path / model.MANIFEST).read_text())
    assert manifest["revision"] == model.REVISION
    assert manifest["sha256"][model.ONNX] == hashlib.sha256(ONNX).hexdigest()
    assert f"{model.ONNX} {hashlib.sha256(ONNX).hexdigest()}" in said
    again, said = _run(tmp_path, _hub({}))
    assert again == 0 and "already" in said


@pytest.mark.parametrize("lie", [model.ONNX, model.TOKENIZER])
def test_a_file_that_is_not_the_commits_is_not_kept(tmp_path: Path, lie: str) -> None:
    status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}, lie=lie))
    assert status == 1 and "does not match" in said
    assert not (tmp_path / model.MANIFEST).exists()
    assert not (tmp_path / lie).exists()
    assert not list(tmp_path.rglob("*.part"))


def test_a_pinned_hash_is_checked_besides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(fetch_model.PINNED, model.ONNX, "0" * 64)
    status, _ = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 1


def test_a_revision_without_the_export_says_so(tmp_path: Path) -> None:
    status, said = _run(tmp_path, _hub(SMALL))
    assert status == 2 and model.ONNX in said
