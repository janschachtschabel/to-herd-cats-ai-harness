"""The embedding model installed from the administration (`model_install.py`), against a
stand-in huggingface.co: the button's states, refusals and errors, the routes and that a
process holds the model afterwards without a restart."""

import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest

from app.core import memory
from app.core.config import Settings, get_settings
from app.core.errors import Conflict
from app.modules.search import embedder, model, model_install
from app.stack import fetch_model
from tests.factories_wiki import Wiki
from tests.support.fake_embedder import FakeEmbedder
from tests.test_fetch_model import ONNX, SMALL, _hub

URL = "/api/ai/embedding-index"
FILES = {model.ONNX: ONNX, **SMALL}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Settings]:
    """One process does everything, nothing set: the root docker-compose.yml's app."""
    settings = get_settings()
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "model_dir", None)
    monkeypatch.setattr(settings, "role", "all")
    monkeypatch.setattr(fetch_model, "PINNED", {})
    monkeypatch.setattr(memory, "available", lambda: 8 * 1024 * embedder.MIB)
    embedder.forget()
    yield settings
    embedder.forget()


def _installer(transport: httpx.BaseTransport) -> model_install.ModelInstall:
    return model_install.ModelInstall(
        lambda: httpx.Client(transport=transport, base_url=fetch_model.BASE)
    )


def _own(settings: Settings) -> Path:
    return settings.data_dir / embedder.OWN


def _code(act: Callable[[], object]) -> str:
    with pytest.raises(Conflict) as refused:
        act()
    return refused.value.code


def test_a_press_brings_the_model_and_the_process_holds_it(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(embedder, "load", lambda directory, *, role: FakeEmbedder())
    installer = _installer(_hub(FILES))
    assert embedder.loaded(here) is None and not embedder.wanted(here)
    before = installer.view(here)
    assert (before.offered, before.installed, before.running, before.obstacle) == (
        True,
        False,
        False,
        None,
    )
    installer.start(here)
    installer.join()
    after = installer.view(here)
    assert (after.installed, after.running, after.error) == (True, False, None)
    assert after.obstacle == model_install.PRESENT
    assert embedder.problem(_own(here)) is None
    assert embedder.loaded(here) is not None  # without a restart


def test_a_removed_model_is_dropped(here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(embedder, "load", lambda directory, *, role: FakeEmbedder())
    installer = _installer(_hub(FILES))
    installer.start(here)
    installer.join()
    assert embedder.loaded(here) is not None
    assert installer.remove(here) is True
    assert not _own(here).exists() and embedder.loaded(here) is None
    assert installer.remove(here) is False
    assert installer.view(here).obstacle is None


class _Held(httpx.BaseTransport):
    """The stand-in, holding the first answer back until `go`."""

    def __init__(self) -> None:
        self.asked, self.go = threading.Event(), threading.Event()
        self.hub = _hub(FILES)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self.asked.set()
        assert self.go.wait(10)
        return self.hub.handle_request(request)


def test_one_at_a_time_and_a_cancel_leaves_nothing(here: Settings) -> None:
    held = _Held()
    installer = _installer(held)
    installer.start(here)
    assert held.asked.wait(10) and installer.view(here).running
    assert _code(lambda: installer.start(here)) == model_install.RUNNING
    assert _code(lambda: installer.remove(here)) == model_install.RUNNING
    assert installer.cancel() is True
    held.go.set()
    installer.join()
    view = installer.view(here)
    assert (view.running, view.error, view.installed, view.obstacle) == (False, None, False, None)
    assert not _own(here).exists()
    assert installer.cancel() is False


@pytest.mark.parametrize(
    ("transport", "code"),
    [
        (_hub(FILES, lie=model.ONNX), "check_failed"),
        (httpx.MockTransport(lambda _: httpx.Response(503)), "unreachable"),
        (httpx.MockTransport(lambda _: httpx.Response(200, content=b"{")), "failed"),
    ],
)
def test_a_failure_is_told_and_can_be_tried_again(
    here: Settings, transport: httpx.BaseTransport, code: str
) -> None:
    installer = _installer(transport)
    installer.start(here)
    installer.join()
    view = installer.view(here)
    assert (view.error, view.running) == (f"embedding_model.{code}", False)
    assert not _own(here).exists() and view.obstacle is None


def test_no_network_and_a_full_disk_have_their_own_words() -> None:
    assert model_install.code_of(httpx.ConnectError("x")) == "embedding_model.unreachable"
    assert model_install.code_of(OSError(28, "full")) == "embedding_model.disk_error"
    assert model_install.code_of(ValueError()) == "embedding_model.failed"


def test_what_keeps_it_from_beginning(here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    def start() -> str:
        return _code(lambda: _installer(_hub(FILES)).start(here))

    with monkeypatch.context() as m:
        m.setattr(memory, "available", lambda: embedder.LOAD_MEMORY - 1)
        assert start() == "embedding_model.memory_low"
    with monkeypatch.context() as m:
        m.setattr(model_install, "_disk_free", lambda _: model.DOWNLOAD_BYTES)
        assert start() == "embedding_model.disk_low"
    with monkeypatch.context() as m:
        m.setattr(here, "data_dir", here.data_dir / "missing")
        assert start() == "embedding_model.not_writable"
    with monkeypatch.context() as m:
        m.setattr(model_install.importlib.util, "find_spec", lambda _: None)
        assert start() == "embedding_model.runtime_missing"
    for name, value in (("role", "api"), ("model_dir", here.data_dir)):
        with monkeypatch.context() as m:
            m.setattr(here, name, value)
            assert start() == model_install.NOT_HERE
            assert not _installer(_hub(FILES)).view(here).offered


def test_too_little_memory_holds_only_the_installed_model_back(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It is the whole app's process: rather no search by meaning than no app. A place
    the operator fills stays the operator's to size."""
    monkeypatch.setattr(embedder, "load", lambda directory, *, role: FakeEmbedder())
    installer = _installer(_hub(FILES))
    installer.start(here)
    installer.join()
    monkeypatch.setattr(memory, "available", lambda: 100 * embedder.MIB)
    assert embedder.loaded(here) is None
    assert installer.view(here).load_problem == "search.memory_low"
    monkeypatch.setattr(here, "model_dir", _own(here))
    embedder.forget()
    assert embedder.loaded(here) is not None


async def test_the_routes(wiki: Wiki, here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    installer = _installer(_hub(FILES))
    monkeypatch.setattr(model_install, "_INSTALLER", installer)
    for method in ("POST", "DELETE"):
        r = await wiki.moderator.request(method, f"{URL}/model")
        assert r.status_code == 404 and r.json()["error"]["code"] == "ai.not_found"
    r = await wiki.admin.post(f"{URL}/model")
    assert r.status_code == 202, r.text
    installer.join()
    body = (await wiki.admin.get(URL)).json()
    assert body["model_present"] is True and body["install"]["installed"] is True
    r = await wiki.admin.post(f"{URL}/model")
    assert r.status_code == 409 and r.json()["error"]["code"] == model_install.PRESENT
    r = await wiki.admin.delete(f"{URL}/model")
    assert r.status_code == 200 and r.json()["model_present"] is False
    for action in ("embedding_model.install_started", "embedding_model.removed"):
        audit = await wiki.admin.get("/api/admin/audit", params={"action": action})
        assert len(audit.json()["items"]) == 1, action
