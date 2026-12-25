"""The embedding model installed from the administration (`model_install.py`), against a
stand-in huggingface.co: the button's states, refusals and errors, the routes and that a
process holds the model afterwards without a restart."""

import gc
import threading
import weakref
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from app.core import memory
from app.core.config import Settings, get_settings
from app.core.errors import Conflict
from app.modules.search import embedder, model, model_install, near
from app.stack import fetch_model, hub_files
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
    # The stand-in embedder needs no ONNX Runtime, and CI runs without that extra.
    monkeypatch.setattr(model_install, "_runtime_here", lambda: True)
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
    assert installer.view(here).cancelling and installer.cancel() is False  # told once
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
        m.setattr(model_install, "_runtime_here", lambda: False)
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


def test_a_removed_model_leaves_the_memory(here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    """Loaded for a search (`near._load`), whose future is kept (review 25.12.2026, 1)."""
    monkeypatch.setattr(embedder, "load", lambda directory, *, role: FakeEmbedder())
    monkeypatch.setattr(near, "_loading", None)
    installer = _installer(_hub(FILES))
    installer.start(here)
    installer.join()
    near._load(here).result(10)
    held = weakref.ref(embedder.at_hand(here)[0])
    assert held() is not None
    installer.remove(here)
    gc.collect()
    assert held() is None


def test_a_cancel_never_waits_for_a_file_or_a_load(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It is called on the event loop; a removal waits while a model loads (review, 2)."""
    removing, go = threading.Event(), threading.Event()

    def clear(_: Path) -> None:
        removing.set()
        assert go.wait(10)

    monkeypatch.setattr(model_install, "_clear", clear)
    installer = _installer(_hub(FILES))
    thread = threading.Thread(target=installer.remove, args=(here,))
    thread.start()
    assert removing.wait(10)
    cancelled = threading.Thread(target=installer.cancel)
    cancelled.start()
    cancelled.join(5)
    waited = cancelled.is_alive()
    assert _code(lambda: installer.start(here)) == model_install.RUNNING
    go.set()
    thread.join(10)
    assert not waited


def test_what_a_killed_fetch_left_stands_in_nobodys_way(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    left = _own(here) / "onnx" / "model.onnx.1-ab.part"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"x" * 1000)
    needed = model.DOWNLOAD_BYTES + model_install.DISK_MARGIN
    monkeypatch.setattr(model_install, "_disk_free", lambda _: needed - 1000)
    assert _installer(_hub(FILES)).view(here).obstacle is None
    monkeypatch.setattr(here, "role", "api")
    model_install.tidy(here)
    assert left.exists()  # not this process's to clear
    monkeypatch.setattr(here, "role", "all")
    model_install.tidy(here)
    assert not _own(here).exists()
    installer = _installer(_hub(FILES))
    monkeypatch.setattr(model_install, "_disk_free", lambda _: needed)
    installer.start(here)
    installer.join()
    model_install.tidy(here)
    assert embedder.problem(_own(here)) is None  # a whole one stays


def test_a_cancel_at_the_very_end_still_counts(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    whole = fetch_model.download
    installer = _installer(_hub(FILES))

    def download(*args: object, **kwargs: object) -> None:
        whole(*args, **kwargs)  # type: ignore[arg-type]
        assert installer.cancel() is True

    monkeypatch.setattr(fetch_model, "download", download)
    installer.start(here)
    installer.join()
    assert not installer.view(here).installed and not _own(here).exists()


def test_a_directory_filled_later_is_not_told_as_broken(here: Settings, tmp_path: Path) -> None:
    place = tmp_path / "models"
    here.model_dir = place  # put back by the fixture's monkeypatch
    assert embedder.loaded(here) is None
    fetch_model.download(
        place, httpx.Client(transport=_hub(FILES)), said=print, came=lambda _: None
    )
    assert _installer(_hub(FILES)).view(here).load_problem is None


def test_a_removal_the_disk_refuses_is_told(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(_: Path) -> None:
        raise PermissionError

    monkeypatch.setattr(model_install, "_clear", refused)
    installer = _installer(_hub(FILES))
    assert _code(lambda: installer.remove(here)) == model_install.DISK_ERROR
    assert not installer.view(here).running


def test_the_download_takes_the_ways_out_of_the_app(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[tuple[float, str | None]] = []
    monkeypatch.setattr(hub_files, "client", lambda s, proxy: asked.append((s, proxy)))
    model_install._client()
    monkeypatch.setattr(here, "ai_egress_proxy", SecretStr("http://proxy.test:3128"))
    model_install._client()
    assert [proxy for _, proxy in asked] == [None, "http://proxy.test:3128"]


def test_no_thread_to_be_had_is_told_and_can_be_tried_again(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(_: threading.Thread) -> None:
        raise RuntimeError("can't start new thread")

    installer = _installer(_hub(FILES))
    with monkeypatch.context() as patched:
        patched.setattr(threading.Thread, "start", refused)
        assert _code(lambda: installer.start(here)) == model_install.FAILED
    view = installer.view(here)
    assert not view.running and view.error == model_install.FAILED
    installer.start(here)
    installer.join()
    assert installer.view(here).installed


async def test_the_route_cancels_a_running_fetch(
    wiki: Wiki, here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = _Held()
    installer = _installer(held)
    monkeypatch.setattr(model_install, "_INSTALLER", installer)
    assert (await wiki.admin.post(f"{URL}/model")).status_code == 202
    r = await wiki.admin.delete(f"{URL}/model")
    assert r.status_code == 409 and r.json()["error"]["code"] == model_install.RUNNING
    for _ in range(2):
        r = await wiki.admin.post(f"{URL}/model/cancel")
        assert r.status_code == 200 and r.json()["install"]["cancelling"] is True
    held.go.set()
    installer.join()
    audit = await wiki.admin.get(
        "/api/admin/audit", params={"action": "embedding_model.install_cancelled"}
    )
    assert len(audit.json()["items"]) == 1


async def test_the_routes(wiki: Wiki, here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    installer = _installer(_hub(FILES))
    monkeypatch.setattr(model_install, "_INSTALLER", installer)
    for method, path in (("POST", "model"), ("POST", "model/cancel"), ("DELETE", "model")):
        r = await wiki.moderator.request(method, f"{URL}/{path}")
        assert r.status_code == 404 and r.json()["error"]["code"] == "ai.not_found"
    r = await wiki.admin.post(f"{URL}/model")
    assert r.status_code == 202, r.text
    installer.join()
    body = (await wiki.admin.get(URL)).json()
    assert body["model_present"] is True and body["install"]["installed"] is True
    r = await wiki.admin.post(f"{URL}/model")
    assert r.status_code == 409 and r.json()["error"]["code"] == model_install.PRESENT
    r = await wiki.admin.post(f"{URL}/model/cancel")  # too late: the model stays
    assert r.status_code == 200 and r.json()["model_present"] is True
    r = await wiki.admin.delete(f"{URL}/model")
    assert r.status_code == 200 and r.json()["model_present"] is False
    for action in ("embedding_model.install_started", "embedding_model.removed"):
        audit = await wiki.admin.get("/api/admin/audit", params={"action": action})
        assert len(audit.json()["items"]) == 1, action
