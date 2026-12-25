"""A process killed while it loads the installed model does not load it again by itself
(review 25.12.2026, A-1): in role `all` it is the whole app, and a container that starts
again would be killed again. A killed process is a child that ends without a word."""

import os
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from app.core import memory
from app.core.config import Settings, get_settings
from app.modules.search import embedder, load_mark, model_install, near
from app.stack import fetch_model
from tests.factories_wiki import Wiki
from tests.support.fake_embedder import FakeEmbedder
from tests.test_fetch_model import _hub
from tests.test_model_install import FILES, URL


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Settings]:
    """The root docker-compose.yml's app with the model installed, not loaded yet."""
    settings = get_settings()
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "model_dir", None)
    monkeypatch.setattr(settings, "role", "all")
    monkeypatch.setattr(fetch_model, "PINNED", {})
    monkeypatch.setattr(memory, "available", lambda: 8 * 1024 * embedder.MIB)
    monkeypatch.setattr(model_install, "_runtime_here", lambda: True)
    monkeypatch.setattr(embedder, "load", lambda directory, *, role: FakeEmbedder())
    with httpx.Client(transport=_hub(FILES), base_url=fetch_model.BASE) as client:
        fetch_model.download(_own(settings), client, said=lambda _: None, came=lambda _: None)
    embedder.forget()
    yield settings
    embedder.forget()


def _own(settings: Settings) -> Path:
    return settings.data_dir / embedder.OWN


def _mark(settings: Settings) -> Path:
    return _own(settings) / load_mark.MARK


def _killed_in(place: Path) -> None:
    """Another process, gone while it held the mark: no `finally` runs."""
    code = (
        "import os, sys; from pathlib import Path; from app.modules.search import load_mark\n"
        "with load_mark.held(Path(sys.argv[1])): os._exit(137)"
    )
    ended = subprocess.run([sys.executable, "-c", code, str(place)], env=dict(os.environ))  # noqa: S603
    assert ended.returncode == 137


def test_a_killed_load_is_not_begun_again_by_itself(here: Settings) -> None:
    _killed_in(_own(here))
    assert embedder.loaded(here) is None  # the index loop's way
    embedder.forget()  # the next start
    near._load(here).result(10)  # a search's way
    assert embedder.at_hand(here) == (None, True)
    view = model_install.ModelInstall().view(here)
    assert (view.installed, view.load_problem) == (True, "search.load_interrupted")


def test_the_mark_is_there_while_it_loads_and_first_embeds_and_gone_after(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str, bool]] = []

    class Seeing(FakeEmbedder):
        def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
            seen.append(("embed", _mark(here).exists()))
            return super().embed(texts, query=query)

    def load(directory: Path, *, role: str) -> FakeEmbedder:
        seen.append(("load", _mark(here).exists()))
        return Seeing()

    monkeypatch.setattr(embedder, "load", load)
    assert embedder.loaded(here) is not None
    assert seen == [("load", True), ("embed", True)]
    assert not _mark(here).exists()


def test_a_load_that_fails_leaves_no_mark(here: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    class Broken(FakeEmbedder):
        def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
            raise RuntimeError

    for given in (None, Broken()):
        embedder.forget()
        monkeypatch.setattr(embedder, "load", lambda directory, *, role, given=given: given)
        assert embedder.loaded(here) is None
        assert not _mark(here).exists()
    assert embedder.why_not(here) == "search.model_unreadable"


def test_an_orderly_stop_during_a_load_is_no_crash_but_keeps_an_earlier_one(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    loading, go = threading.Event(), threading.Event()

    def load(directory: Path, *, role: str) -> FakeEmbedder:
        loading.set()
        assert go.wait(10)
        return FakeEmbedder()

    monkeypatch.setattr(embedder, "load", load)
    thread = threading.Thread(target=embedder.loaded, args=(here,))
    thread.start()
    assert loading.wait(10) and _mark(here).exists()
    load_mark.leave()  # what the app's shutdown does, should the load outlast it
    assert not _mark(here).exists()
    go.set()
    thread.join(10)
    _killed_in(_own(here))
    load_mark.leave()  # not this process's: a restart alone does not try it again
    assert _mark(here).exists()


def test_a_directory_the_operator_fills_is_never_marked(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    _killed_in(_own(here))
    monkeypatch.setattr(here, "model_dir", _own(here))
    assert embedder.loaded(here) is not None


def test_a_disk_that_takes_no_mark_does_not_keep_the_model_away(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(load_mark, "MARK", "missing/loading")
    assert embedder.loaded(here) is not None


def test_what_the_page_hears_while_it_is_not_decided(
    here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A-2: right after an installation nobody has tried to load it yet."""
    installer = model_install.ModelInstall()
    assert installer.view(here).loading is True
    assert embedder.loaded(here) is not None
    assert installer.view(here).loading is False
    embedder.forget()
    monkeypatch.setattr(memory, "available", lambda: 1)
    assert embedder.loaded(here) is None
    view = installer.view(here)
    assert (view.loading, view.load_problem) == (False, "search.memory_low")
    monkeypatch.setattr(here, "model_dir", _own(here))
    embedder.forget()
    assert installer.view(here).loading is False  # an API may never need to


async def test_the_route_tries_again(wiki: Wiki, here: Settings) -> None:
    _killed_in(_own(here))
    assert embedder.loaded(here) is None
    r = await wiki.moderator.post(f"{URL}/model/load")
    assert r.status_code == 404 and r.json()["error"]["code"] == "ai.not_found"
    body = (await wiki.admin.post(f"{URL}/model/load")).json()
    assert (body["install"]["load_problem"], body["install"]["loading"]) == (None, True)
    assert body["semantic"] is False
    held = embedder.loaded(here)
    assert held is not None
    r = await wiki.admin.post(f"{URL}/model/load")  # nothing to try: it stays
    assert r.status_code == 200 and r.json()["install"]["loading"] is False
    assert embedder.loaded(here) is held
    audit = await wiki.admin.get(
        "/api/admin/audit", params={"action": "embedding_model.load_retried"}
    )
    assert len(audit.json()["items"]) == 1


async def test_the_route_is_only_where_the_app_installs(
    wiki: Wiki, here: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(here, "role", "api")
    r = await wiki.admin.post(f"{URL}/model/load")
    assert r.status_code == 409 and r.json()["error"]["code"] == model_install.NOT_HERE


def test_a_removal_takes_the_mark_along(here: Settings) -> None:
    _killed_in(_own(here))
    assert embedder.loaded(here) is None
    model_install.ModelInstall().remove(here)
    assert not _own(here).exists() and embedder.why_not(here) is None
