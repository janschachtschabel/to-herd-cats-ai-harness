"""`python -m app.stack fetch-docling-models` (plan M5 rest, task 8) against a stand-in
huggingface.co: every file by its pinned size and hash, the card's licence as pinned,
the manifest last. The real files are the workflow `Models`' job `convert`."""

import hashlib
import io
from pathlib import Path

import httpx
import pytest

from app.modules.conversion import docling_models
from app.modules.conversion.docling_models import MANIFEST, PinnedFile, PinnedModel, missing
from app.stack import fetch_docling
from app.stack.__main__ import main

CARD = b"---\nlicense: apache-2.0\ntags:\n- layout\n---\n\n# Model\n\nlicense: other\n"
WEIGHTS = b"weights" * 1000


def _blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def _model(card: bytes, *, licence: str = "apache-2.0") -> PinnedModel:
    return PinnedModel(
        "someone/layout",
        "a" * 40,
        licence,
        (
            PinnedFile("README.md", len(card), blob=_blob(card)),
            PinnedFile(
                "model.safetensors", len(WEIGHTS), sha256=hashlib.sha256(WEIGHTS).hexdigest()
            ),
        ),
    )


@pytest.fixture
def pinned(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    _pin(monkeypatch, _model(CARD))
    return monkeypatch


def _pin(monkeypatch: pytest.MonkeyPatch, model: PinnedModel) -> None:
    monkeypatch.setattr(docling_models, "MODELS", (model,))


def _hub(files: dict[str, bytes], asked: list[str] | None = None) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        prefix = f"/someone/layout/resolve/{'a' * 40}/"
        assert request.url.path.startswith(prefix), request.url.path
        name = request.url.path.removeprefix(prefix)
        if asked is not None:
            asked.append(name)
        return httpx.Response(200, content=files[name])

    return httpx.MockTransport(handle)


def _run(into: Path, transport: httpx.MockTransport) -> tuple[int, str]:
    out = io.StringIO()
    with httpx.Client(transport=transport) as client:
        return fetch_docling.fetch(into, out=out, client=client), out.getvalue()


FILES = {"README.md": CARD, "model.safetensors": WEIGHTS}


def test_the_models_land_where_docling_looks_with_their_licence_said(
    tmp_path: Path, pinned: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    status, said = _run(tmp_path, _hub(FILES, asked))
    assert status == 0, said
    assert missing(tmp_path / "docling") == []
    assert (tmp_path / "docling/someone--layout/model.safetensors").read_bytes() == WEIGHTS
    assert f"someone/layout at {'a' * 40}: licence apache-2.0" in said
    assert asked == ["README.md", "model.safetensors"]  # the card before the weights
    assert _run(tmp_path, _hub({}))[0] == 0  # there already: nothing is asked


@pytest.mark.parametrize("lie", sorted(FILES))
def test_a_file_that_is_not_the_pinned_one_is_not_kept(
    tmp_path: Path, pinned: pytest.MonkeyPatch, lie: str
) -> None:
    status, said = _run(tmp_path, _hub({**FILES, lie: FILES[lie][:-1] + b"?"}))
    assert status == 1 and "does not match" in said
    assert not (tmp_path / "docling" / MANIFEST).exists()
    assert not (tmp_path / "docling/someone--layout" / lie).exists()


@pytest.mark.parametrize(
    "card",
    [
        b"---\nlicense: cc-by-nc-4.0\n---\nlicense: apache-2.0\n",
        b"---\ntags: []\n---\n",
        b"license: apache-2.0\n",
    ],
)
def test_a_card_that_says_another_licence_stops_the_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, card: bytes
) -> None:
    _pin(monkeypatch, _model(card))
    asked: list[str] = []
    status, said = _run(tmp_path, _hub({**FILES, "README.md": card}, asked))
    assert status == 3 and "licence" in said and "apache-2.0" in said
    assert asked == ["README.md"]
    assert not (tmp_path / "docling" / MANIFEST).exists()


def test_a_host_that_is_away_is_one_line(
    tmp_path: Path, pinned: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    away = httpx.MockTransport(lambda _: httpx.Response(503))
    pinned.setattr(fetch_docling, "client", lambda: httpx.Client(transport=away))
    assert main(["fetch-docling-models", "--into", str(tmp_path)]) == 1
    assert capsys.readouterr().out == "fetch-docling-models: README.md answered 503\n"
