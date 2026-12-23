"""Review of M5 rest Task 11 (RA11-3..RA11-5): races of the triggers, the index loop
and the generation switch, on the committed database. Each fails now and should pass
after a fix."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select

from app.core.models_base import utcnow
from app.modules.search import index_metrics, indexer, model
from app.modules.search.chunk_models import EmbeddingIndex, IndexJob, SearchChunk
from app.modules.search.index_repository import IndexRepository
from app.worker.indexing import IndexLoop
from tests.factories import login
from tests.factories_conversion import converted, team_page, uploaded
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.fake_embedder import FakeEmbedder


@pytest.fixture
def outcomes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    seen: list[str] = []
    monkeypatch.setattr(index_metrics, "counted", seen.append)
    return seen


def _loop(real_db: RealDb) -> IndexLoop:
    clock = SettableClock(utcnow() + timedelta(hours=1))
    return IndexLoop(
        real_db.database, clock=clock, paused=lambda: False, load=lambda s: FakeEmbedder()
    )


async def _owner(real_db: RealDb, make_real_client: MakeRealClient) -> AsyncClient:
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    return owner


async def _drain(loop: IndexLoop) -> None:
    for _ in range(20):
        if not await loop.round():
            return


async def _chunks(real_db: RealDb, source: dict[str, Any]) -> list[SearchChunk]:
    async with real_db.database.session_factory() as session:
        return list(
            await session.scalars(select(SearchChunk).where(SearchChunk.source_id == source["id"]))
        )


async def test_ra11_3_a_write_during_the_switch_of_generations_succeeds(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """While `indexer.settle` drops the old generation (its chunks cascade: seconds on
    a big index), a writer's trigger still sees it, queues a job for it and fails at
    the job's foreign key once the switch commits: the person's save is a 500."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    await _drain(_loop(real_db))
    async with real_db.database.session_factory() as session, session.begin():
        building = await indexer.start(session, real_db.org_id, model.NAME, utcnow())
    fresh = (await owner.get(f"/api/pages/{page['id']}")).json()
    async with real_db.database.session_factory() as switching, switching.begin():
        await switching.execute(delete(IndexJob).where(IndexJob.index_id == building.id))
        assert await indexer.settle(switching, building.id, utcnow())  # not yet committed
        saving = asyncio.ensure_future(
            owner.patch(
                f"/api/pages/{page['id']}",
                json={"content_md": "neu", "version": fresh["version"]},
            )
        )
        await waiting_for_locks(real_db, 1)
    try:
        r = await saving
    except Exception as error:  # noqa: BLE001 - the test client raises what the app raised
        pytest.fail(f"the save failed: {type(error).__name__}")
    assert r.status_code == 200, r.text


async def test_ra11_4_a_source_made_while_a_generation_starts_is_in_it(
    real_db: RealDb, make_real_client: MakeRealClient, outcomes: list[str]
) -> None:
    """`indexer.start` seeds jobs from its snapshot; a page committed while it runs is
    not in the snapshot, and its trigger did not see the new generation: once the new
    generation replaces the old one, the page is in no index until someone edits it."""
    owner = await _owner(real_db, make_real_client)
    page = await team_page(owner)
    await _drain(_loop(real_db))
    async with real_db.database.session_factory() as starting, starting.begin():
        await indexer.start(starting, real_db.org_id, model.NAME, utcnow())  # not committed
        creating = asyncio.ensure_future(
            owner.post(
                f"/api/spaces/{page['space_id']}/pages",
                json={"title": "Neu", "content_md": "während des Starts angelegt"},
            )
        )
        await waiting_for_locks(real_db, 1)  # its trigger waits for the generations' lock
    r = await creating
    assert r.status_code == 201, r.text
    await _drain(_loop(real_db))
    async with real_db.database.session_factory() as session:
        states = list(await session.scalars(select(EmbeddingIndex.state)))
    assert states == ["ready"]
    assert await _chunks(real_db, page)
    assert await _chunks(real_db, r.json())


async def _file(real_db: RealDb, owner: AsyncClient) -> dict[str, Any]:
    page = await team_page(owner)
    file = await uploaded(owner, page, "notiz.txt", b"Notiz")
    async with real_db.database.session_factory() as session, session.begin():
        await converted(session, file["id"], "Die Notiz zum Urlaub")
    return file


def _lock_while_writing(
    monkeypatch: pytest.MonkeyPatch, real_db: RealDb, owner: AsyncClient, file: dict[str, Any]
) -> list[asyncio.Future[Any]]:
    """The file is locked for AI while the loop's write transaction holds its job."""
    locking: list[asyncio.Future[Any]] = []
    original = IndexRepository.replace_chunks

    async def replace(self: IndexRepository, job: Any, version: int, pieces: Any) -> None:
        if str(job.source_id) == file["id"] and not locking:
            locking.append(
                asyncio.ensure_future(
                    owner.put(
                        f"/api/attachments/{file['id']}/ai-lock",
                        json={"no_ai": True, "version": file["version"]},
                    )
                )
            )
            await waiting_for_locks(real_db, 1)
        await original(self, job, version, pieces)

    monkeypatch.setattr(IndexRepository, "replace_chunks", replace)
    return locking


async def test_ra11_5_a_file_locked_while_its_chunks_are_written_has_none(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    outcomes: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Decision 15: a lock takes the chunks in its own transaction. The loop holds the
    conversion's row, not the attachment's (or its page's): a lock that commits around
    the loop's write deletes nothing (the chunks are not committed yet) and leaves the
    locked file's chunks in the index until a worker with a model works the new job."""
    owner = await _owner(real_db, make_real_client)
    file = await _file(real_db, owner)
    locking = _lock_while_writing(monkeypatch, real_db, owner, file)
    await _loop(real_db).round()
    (answer,) = [await lock for lock in locking]
    assert answer.status_code == 200, answer.text
    assert await _chunks(real_db, file) == []


async def test_ra11_5_a_file_locked_while_it_is_indexed_again_is_no_deadlock(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    outcomes: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With chunks from before, the lock's trigger deletes them and waits for the job
    the loop holds, while the loop waits for the chunks the trigger deleted."""
    owner = await _owner(real_db, make_real_client)
    file = await _file(real_db, owner)
    await _drain(_loop(real_db))
    assert await _chunks(real_db, file)
    async with real_db.database.session_factory() as session, session.begin():
        await converted(session, file["id"], "Die Notiz, neu umgewandelt")
    locking = _lock_while_writing(monkeypatch, real_db, owner, file)
    try:
        await _loop(real_db).round()
        (answer,) = [await lock for lock in locking]
    except Exception as error:  # noqa: BLE001 - whichever side PostgreSQL ends
        pytest.fail(f"one side was ended: {type(error).__name__}")
    assert answer.status_code == 200, answer.text
    assert await _chunks(real_db, file) == []
