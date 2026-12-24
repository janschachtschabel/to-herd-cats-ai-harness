"""The search by meaning in tests (plan M5 rest, task 12): the deterministic stand-in
model loaded in this process as the real one would be, without loading anything.

`model_loaded` puts `FakeEmbedder` at `HERD_MODEL_DIR`; `hybrid` also indexes whatever
changed before each search, and fails a test whose search fell back to full text for
another reason than the input's own (`near.WORDS`); `search_mode` runs a test in both
modes (`both_modes`, for `pytestmark`): as ever, and combined."""

import time
import uuid
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import embedder, near
from tests.factories_index import Indexing, indexing, model_dir
from tests.support.fake_embedder import FakeEmbedder

__all__ = ["both_modes", "hybrid", "indexing", "model_dir", "model_loaded", "search_mode"]

both_modes = pytest.mark.usefixtures("search_mode")
FELL_BACK = {"no_model", "loading", "no_index", "timeout", "busy", "failed"}


def unit_of(session: AsyncSession) -> Callable[[], AbstractAsyncContextManager[AsyncSession]]:
    @asynccontextmanager
    async def unit() -> AsyncIterator[AsyncSession]:
        yield session

    return unit


@pytest.fixture
def model_loaded(model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeEmbedder]:
    fake = FakeEmbedder()
    monkeypatch.setitem(embedder._LOADED, model_dir, (fake, time.monotonic()))
    yield fake


@pytest.fixture
def hybrid(
    indexing: Indexing, model_loaded: FakeEmbedder, monkeypatch: pytest.MonkeyPatch
) -> Iterator[list[str]]:
    """The outcomes of every search the test made."""
    outcomes: list[str] = []
    prepare, counted = near.prepare, near.counted

    async def indexed_first(units: near.Units, org_id: uuid.UUID, q: str, **kw: Any) -> Any:
        await indexing.run()
        return await prepare(units, org_id, q, **{**kw, "wait": 30.0})

    def noted(outcome: str) -> None:
        counted(outcome)
        outcomes.append(outcome)

    monkeypatch.setattr(near, "prepare", indexed_first)
    monkeypatch.setattr(near, "counted", noted)
    yield outcomes
    assert not FELL_BACK & set(outcomes), outcomes


@pytest.fixture(params=["full_text", "hybrid"])
def search_mode(request: pytest.FixtureRequest) -> str:
    if request.param == "hybrid":
        request.getfixturevalue("hybrid")
    return str(request.param)
