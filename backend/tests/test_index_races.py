"""Races at the semantic index (plan M5 rest, task 11) on the committed database: a
source changed while its chunks are embedded, two loops at once, a new generation
while one builds, and the switch to a new generation in one transaction."""

import asyncio
import threading
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, update

from app.core.errors import Conflict
from app.core.models_base import utcnow
from app.modules.search import index_metrics, indexer, model
from app.modules.search.chunk_models import EmbeddingIndex, IndexJob, IndexState, SearchChunk
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page
from app.worker.indexing import IndexLoop
from tests.factories import login
from tests.factories_conversion import team_page
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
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
    assert chunk.text.endswith("zweite") and chunk.source_version == 3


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


async def _committed(real_db: RealDb, statement: Any) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(statement)


async def test_a_source_somebody_is_changing_is_left_and_worked_later(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """RA11-6: the loop never waits for a writer while it holds a row."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    this = Page.id == page["id"]
    await _drain(_loop(real_db, FakeEmbedder()))
    await _committed(real_db, update(Page).where(this).values(content_md="erste"))
    outcomes.clear()
    async with real_db.database.session_factory() as writing, writing.begin():
        await writing.execute(select(Page.id).where(this).with_for_update())
        async with asyncio.timeout(20):
            await _loop(real_db, FakeEmbedder()).round()
        assert set(outcomes) == {"changed"}
    await _drain(_loop(real_db, FakeEmbedder()))
    (chunk,) = await _chunks(real_db, page)
    assert chunk.text.endswith("erste")


async def test_a_switch_gives_way_to_an_open_writer(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """A writer that wrote before the switch may need rows others hold: the switch waits
    half a second at most and comes with a later round."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    loop = _loop(real_db, FakeEmbedder())
    await _drain(loop)
    async with real_db.database.session_factory() as session, session.begin():
        building = await indexer.start(session, real_db.org_id, model.NAME, utcnow())
        await session.execute(delete(IndexJob).where(IndexJob.index_id == building.id))
    async with real_db.database.session_factory() as writing, writing.begin():
        await writing.execute(update(Page).where(Page.id == page["id"]).values(title="Offen"))
        await writing.execute(delete(IndexJob).where(IndexJob.index_id == building.id))
        async with asyncio.timeout(20):
            await loop.round()
    async with real_db.database.session_factory() as session:
        states = list(await session.scalars(select(EmbeddingIndex.state)))
    assert sorted(states) == ["building", "ready"]
    await _drain(loop)
    async with real_db.database.session_factory() as session:
        assert list(await session.scalars(select(EmbeddingIndex.id))) == [building.id]


async def test_the_first_generation_waits_for_writers_that_saw_none(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """RA11-4: seeded beside an open writer, its source would be in no index."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    loop = _loop(real_db, FakeEmbedder())
    async with real_db.database.session_factory() as writing, writing.begin():
        await writing.execute(update(Page).where(Page.id == page["id"]).values(title="Offen"))
        assert await loop.round() is False
        async with real_db.database.session_factory() as session:
            assert list(await session.scalars(select(EmbeddingIndex.id))) == []
    await _drain(loop)
    (chunk,) = await _chunks(real_db, page)
    assert chunk.text.startswith("# Offen")


async def test_a_policy_change_and_a_writer_are_no_circle(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """RA11-6: the policy change holds the space and waits for the writer's job; the
    writer then adds a row that refers to the space."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    await _drain(_loop(real_db, FakeEmbedder()))
    space = (await owner.get(f"/api/spaces/{page['space_id']}")).json()
    async with real_db.database.session_factory() as writing, writing.begin():
        await writing.execute(update(Page).where(Page.id == page["id"]).values(title="Offen"))
        changing = asyncio.ensure_future(
            owner.patch(
                f"/api/spaces/{page['space_id']}",
                json={"ai_policy": "none", "version": space["version"]},
            )
        )
        await waiting_for_locks(real_db, 1)
        await writing.execute(
            select(Space.id)
            .where(Space.id == page["space_id"])
            .with_for_update(read=True, key_share=True)
        )
    r = await changing
    assert r.status_code == 200, r.text
    await _drain(_loop(real_db, FakeEmbedder()))
    assert await _chunks(real_db, page) == []
