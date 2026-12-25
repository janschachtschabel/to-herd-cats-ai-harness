"""`python -m app.stack fetch-embedding-model` against a stand-in huggingface.co."""

import errno
import hashlib
import io
import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.modules.search import model
from app.stack import fetch_model, hub_files
from app.stack.__main__ import main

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


def _answering(status: int = 200, body: bytes = b"[]") -> httpx.MockTransport:
    return httpx.MockTransport(lambda _: httpx.Response(status, content=body))


@pytest.mark.parametrize("body", [b"<html>", b'{"error": 1}', b'[{"type": "file"}]', b"[1]"])
def test_an_answer_that_is_no_tree_is_one_line(tmp_path: Path, body: bytes) -> None:
    """RA11-13: never a traceback in a deploy's log."""
    status, said = _run(tmp_path, _answering(body=body))
    assert status in (1, 2)
    assert len(said.splitlines()) == 1 and said.startswith("fetch-embedding-model: ")


def test_a_directory_that_cannot_be_written_is_one_line(tmp_path: Path) -> None:
    (tmp_path / "onnx").write_text("a file where a folder must be")
    status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 1
    last = said.splitlines()[-1]
    assert "could not be written" in last and "Traceback" not in said


def test_two_fetches_at_once_never_share_a_part(tmp_path: Path) -> None:
    """Two worker pods with one claim: each writes a file of its own and renames it."""
    hub = _hub({model.ONNX: ONNX, **SMALL})
    parts: list[set[str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(model.TOKENIZER) and len(parts) == 0:
            parts.append(set())
            status, said = _run(tmp_path, hub)  # the other pod, begun and done meanwhile
            assert status == 0, said
        return hub.handle_request(request)

    first = tmp_path / (model.TOKENIZER + ".part")
    first.write_bytes(b"of another process, still writing")
    status, said = _run(tmp_path, httpx.MockTransport(handle))
    assert status == 0, said
    assert first.read_bytes() == b"of another process, still writing"
    assert (tmp_path / model.TOKENIZER).read_bytes() == SMALL[model.TOKENIZER]


def test_the_part_a_killed_fetch_left_goes_after_an_hour(tmp_path: Path) -> None:
    old, young = (tmp_path / f"{model.TOKENIZER}.{n}.part" for n in ("1-a", "2-b"))
    for part in (old, young):
        part.write_bytes(b"x")
    os.utime(old, (0, 0))
    status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 0, said
    assert not old.exists() and young.exists()


def test_the_manifests_part_goes_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """RC11-7: a full disk at the last step leaves nothing, and what a killed fetch left
    of the manifest goes after an hour like any other part."""
    old = tmp_path / f"{model.MANIFEST}.1-a.part"
    old.write_bytes(b"{")
    os.utime(old, (0, 0))
    real = Path.write_text

    def full(self: Path, *args: Any, **kw: Any) -> int:
        real(self, "{", encoding="utf-8")
        raise OSError(errno.ENOSPC, "No space left on device")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", full)
        status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 1 and "could not be written" in said
    assert not list(tmp_path.rglob("*.part"))


def test_the_manifest_is_renamed_into_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Half a manifest is never read as one, and the last word is the whole model."""
    renamed: list[str] = []
    real = os.replace

    def replace(source: Path, target: Path) -> None:
        renamed.append(Path(target).name)
        real(source, target)

    monkeypatch.setattr(os, "replace", replace)
    assert _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))[0] == 0
    assert renamed[-1] == model.MANIFEST and len(renamed) == len(model.FILES) + 1


def test_a_manifest_without_its_files_is_fetched_again(tmp_path: Path) -> None:
    hub = _hub({model.ONNX: ONNX, **SMALL})
    assert _run(tmp_path, hub)[0] == 0
    (tmp_path / model.ONNX).unlink()
    assert _run(tmp_path, hub)[0] == 0
    assert (tmp_path / model.ONNX).read_bytes() == ONNX


def test_an_optional_fetch_lets_the_worker_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """RA11-13: the chart's init container must not keep the worker (mail, runs,
    reminders) from starting because huggingface.co is away: the index waits."""
    monkeypatch.setattr(fetch_model, "client", lambda: httpx.Client(transport=_answering(503)))
    command = ["fetch-embedding-model", "--into", str(tmp_path)]
    assert main(command) == 1
    assert main([*command, "--optional"]) == 0
    assert "the index waits" in capsys.readouterr().out


def test_an_earlier_releases_weights_are_replaced_and_go(tmp_path: Path) -> None:
    """1.2.0 left 1.2 GB there with the manifest of the same revision."""
    (tmp_path / "onnx").mkdir()
    for name in (*model.FORMER, *SMALL):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_bytes(b"old")
    manifest = {"model": model.REPOSITORY, "revision": model.REVISION}
    (tmp_path / model.MANIFEST).write_text(json.dumps(manifest))
    status, said = _run(tmp_path, _hub({model.ONNX: ONNX, **SMALL}))
    assert status == 0, said
    assert (tmp_path / model.ONNX).read_bytes() == ONNX
    assert not (tmp_path / model.FORMER[0]).exists()
    (tmp_path / model.FORMER[0]).write_bytes(b"left by an update that failed halfway")
    status, said = _run(tmp_path, _answering(503))
    assert status == 0 and "already" in said
    assert not (tmp_path / model.FORMER[0]).exists()


def test_every_piece_is_told_as_it_comes(tmp_path: Path) -> None:
    """A cancel is heard at a piece: on a slow line never only after a whole megabyte."""

    class Slow(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield from (b"a", b"b", b"c")

    want = hub_files.Expected("x", 3, hashlib.sha256(b"abc").hexdigest(), None)
    heard: list[int] = []
    slow = httpx.MockTransport(lambda _: httpx.Response(200, stream=Slow()))
    with httpx.Client(transport=slow, base_url=fetch_model.BASE) as client:
        hub_files.fetch_file(
            client, fetch_model.SOURCE, want, tmp_path, pinned=None, came=heard.append
        )
    assert heard == [1, 1, 1]
