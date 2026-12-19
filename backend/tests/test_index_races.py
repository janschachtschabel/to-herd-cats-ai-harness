"""Races at the semantic index (plan M5 rest, task 11) on the committed database: a
source changed while its chunks are embedded, two loops at once, a new generation
while one builds, and the switch to a new generation in one transaction."""

import asyncio
import threading
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.errors import Conflict
from app.core.models_base import utcnow
from app.modules.search import index_metrics, indexer, model
from app.modules.search.chunk_models import EmbeddingIndex, IndexState, SearchChunk
from app.worker.indexing import IndexLoop
from tests.factories import login
from tests.factories_conversion import team_page
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.support.fake_embedder import FakeEmbedder


class Held(FakeEmbedder):
    """Embeds only once `go` is set, telling `started` first."""

    def __init__(self) -> None:
        super().__init__()
        self.started = threading.Event()
        self.go = threading.Event()

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        self.started.set()
        assert self.go.wait(10)
        return super().embed(texts, query=query)


@pytest.fixture
def outcomes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    seen: list[str] = []
    monkeypatch.setattr(index_metrics, "counted", seen.append)
    return seen


def _loop(real_db: RealDb, embedder: FakeEmbedder) -> IndexLoop:
    clock = SettableClock(utcnow() + timedelta(hours=1))
    return IndexLoop(real_db.database, clock=clock, paused=lambda: False, load=lambda s: embedder)


async def _owner(real_db: RealDb, make_real_client: MakeRealClient) -> AsyncClient:
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    return owner


async def _drain(loop: IndexLoop) -> None:
    for _ in range(20):
        if not await loop.round():
            return


async def _chunks(real_db: RealDb, page: dict[str, Any]) -> list[SearchChunk]:
    async with real_db.database.session_factory() as session:
        return list(
            await session.scalars(select(SearchChunk).where(SearchChunk.source_id == page["id"]))
        )


async def test_a_page_changed_while_embedded_is_indexed_anew(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    await _drain(_loop(real_db, FakeEmbedder()))
    fresh = (await owner.get(f"/api/pages/{page['id']}")).json()
    held = Held()
    loop = _loop(real_db, held)
    r = await owner.patch(
        f"/api/pages/{page['id']}", json={"content_md": "erste", "version": fresh["version"]}
    )
    assert r.status_code == 200, r.text
    working = asyncio.ensure_future(loop.round())
    assert await asyncio.to_thread(held.started.wait, 10)
    r = await owner.patch(
        f"/api/pages/{page['id']}", json={"content_md": "zweite", "version": r.json()["version"]}
    )
    assert r.status_code == 200, r.text
    held.go.set()
    await working
    assert "changed" in outcomes
    await _drain(_loop(real_db, FakeEmbedder()))
    (chunk,) = await _chunks(real_db, page)
    assert chunk.text.endswith("zweite") and chunk.source_version == r.json()["version"]


async def test_two_loops_index_each_source_once(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    owner = await _owner(real_db, make_real_client)
    pages = [await team_page(owner, f"Seite {i}") for i in range(6)]
    first, second = _loop(real_db, FakeEmbedder()), _loop(real_db, FakeEmbedder())
    await _drain(first)  # the first generation: made once
    for page in pages:
        fresh = (await owner.get(f"/api/pages/{page['id']}")).json()
        r = await owner.patch(
            f"/api/pages/{page['id']}", json={"content_md": "neu", "version": fresh["version"]}
        )
        assert r.status_code == 200, r.text
    outcomes.clear()
    await asyncio.gather(_drain(first), _drain(second))
    assert outcomes.count("indexed") == len(pages)
    for page in pages:
        assert len(await _chunks(real_db, page)) == 1


async def test_a_new_generation_builds_beside_the_ready_one_and_replaces_it(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    await _drain(_loop(real_db, FakeEmbedder()))
    async with real_db.database.session_factory() as session, session.begin():
        building = await indexer.start(session, real_db.org_id, model.NAME, utcnow())
    async with real_db.database.session_factory() as session, session.begin():
        with pytest.raises(Conflict):
            await indexer.start(session, real_db.org_id, model.NAME, utcnow())
    async with real_db.database.session_factory() as session:
        states = dict(
            (await session.execute(
                select(EmbeddingIndex.generation, EmbeddingIndex.state)
                .where(EmbeddingIndex.org_id == real_db.org_id)
            )).all()
        )  # fmt: skip
    assert states == {1: IndexState.READY, 2: IndexState.BUILDING}
    assert {c.index_id for c in await _chunks(real_db, page)} != {building.id}
    await _drain(_loop(real_db, FakeEmbedder()))
    async with real_db.database.session_factory() as session:
        left = list(
            await session.scalars(
                select(EmbeddingIndex).where(EmbeddingIndex.org_id == real_db.org_id)
            )
        )
    assert [(g.generation, g.state) for g in left] == [(2, IndexState.READY)]
    assert {c.index_id for c in await _chunks(real_db, page)} == {building.id}
