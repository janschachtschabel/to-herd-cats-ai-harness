"""Jobs at rest in the semantic index (second fix wave of M5 rest Task 11, RC11-1,
RC11-2), on savepoints of the test's connection: PostgreSQL's `now()` stands still, the
loop's clock is set."""

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import indexer, model
from app.modules.search.chunk_models import IndexJob, IndexState
from app.modules.search.source_repository import SourceRepository
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page
from tests.factories_index import Indexing
from tests.factories_wiki import Wiki, new_page

MINUTE = timedelta(minutes=1)
LONG = "\n\n".join(f"Absatz {i}. " + "Wort " * 350 for i in range(40))


async def _now(session: AsyncSession) -> datetime:
    now = await session.scalar(select(func.now()))
    assert isinstance(now, datetime)
    return now


async def _write(session: AsyncSession, page: dict[str, Any], body: str) -> None:
    await session.execute(
        update(Page).where(Page.id == uuid.UUID(page["id"])).values(content_md=body)
    )


async def _states(indexing: Indexing, org: uuid.UUID) -> dict[int, str]:
    return {g.generation: g.state for g in await indexing.generations(org)}


async def test_a_job_left_at_rest_is_worked_in_the_generation_once_it_is_ready(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    org, now = wiki.space.org_id, await _now(session)
    indexing.clock.set(now + MINUTE / 6)
    building = await indexer.start(session, org, model.NAME, now)
    await indexing.run()
    assert await _states(indexing, org) == {2: IndexState.READY}
    await _write(session, page, "b")
    # as if the change had come while it was built
    building.state = IndexState.BUILDING
    await session.flush()
    await indexing.run()
    assert await _states(indexing, org) == {2: IndexState.READY}
    assert len(await indexing.jobs(org)) == 1
    indexing.clock.set(now + 2 * MINUTE)
    await indexing.run()
    assert await indexing.jobs(org) == []
    (chunk,) = await indexing.chunks(page["id"])
    assert (chunk.index_id, chunk.text) == (building.id, "# Urlaub\n\nb")


async def test_a_leased_job_keeps_a_generation_from_its_end(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    org, now = wiki.space.org_id, await _now(session)
    indexing.clock.set(now + MINUTE / 6)
    (generation,) = await indexing.generations(org)
    generation.state = IndexState.BUILDING
    await session.flush()
    await _write(session, page, "b")
    await session.execute(update(IndexJob).values(leased_until=now + 5 * MINUTE))
    await indexing.run()
    assert await _states(indexing, org) == {1: IndexState.BUILDING}


def _changing_after(
    indexing: Indexing, monkeypatch: pytest.MonkeyPatch, batches: int, change: Any
) -> Any:
    """The loop with `change()` awaited once `batches` batches are embedded."""
    loop = indexing.loop()
    original = loop._hold_lease  # noqa: SLF001 -- the moment between two batches

    async def hold(job: Any) -> None:
        assert indexing.model is not None
        if len(indexing.model.calls) == batches:
            await change()
        await original(job)

    monkeypatch.setattr(loop, "_hold_lease", hold)
    assert indexing.model is not None
    indexing.model.calls.clear()
    indexing.outcomes.clear()
    return loop


async def test_a_text_known_old_is_embedded_no_further(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Lang", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, LONG)
    await session.execute(update(IndexJob).values(due_at=now))
    first = now - 5 * MINUTE
    await session.execute(update(IndexJob).values(queued_at=first))
    indexing.clock.set(now + MINUTE / 6)
    loop = _changing_after(indexing, monkeypatch, 1, lambda: _write(session, page, "neu"))
    await loop.round()
    assert indexing.model is not None and len(indexing.model.calls) == 1  # of more than three
    assert indexing.outcomes == ["changed"]
    (job,) = await indexing.jobs(wiki.space.org_id)
    assert (job.queued_at, job.due_at, job.leased_until) == (first, now + MINUTE, None)


async def test_a_policy_changed_meanwhile_is_due_in_a_moment_not_a_minute(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Lang", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, LONG)
    # urgent, as a seeded one, long before the policy changes
    old = now - 5 * MINUTE
    await session.execute(update(IndexJob).values(queued_at=old, due_at=old))
    indexing.clock.set(now + timedelta(seconds=1))

    async def policy() -> None:
        await _write(session, page, "neu")
        await session.execute(
            update(Space).where(Space.id == wiki.space.id).values(ai_policy="none")
        )

    await _changing_after(indexing, monkeypatch, 1, policy).round()
    jobs = {str(j.source_id): j for j in await indexing.jobs(wiki.space.org_id)}
    job = jobs[page["id"]]
    assert job.due_at == now + timedelta(seconds=5) and job.due_at <= job.queued_at


@pytest.mark.parametrize("urgent", [True, False])
async def test_a_busy_source_comes_again_in_a_moment_as_what_it_was(
    wiki: Wiki,
    indexing: Indexing,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    urgent: bool,
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, "b")
    first = now - 5 * MINUTE
    await session.execute(update(IndexJob).values(queued_at=first, due_at=first if urgent else now))
    indexing.clock.set(now + timedelta(seconds=1))

    async def busy(self: SourceRepository, *args: Any) -> bool:
        return False

    monkeypatch.setattr(SourceRepository, "hold", busy)
    await indexing.loop().round()
    (job,) = await indexing.jobs(wiki.space.org_id)
    soon = now + timedelta(seconds=5)
    assert (job.due_at, job.queued_at) == (soon, soon if urgent else first)


async def test_past_the_ten_minutes_a_change_leaves_the_rest_as_it_is(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """A long text somebody keeps typing in is embedded at most once a minute then."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, "b")
    for due in (now + MINUTE / 2, now - MINUTE):
        await session.execute(update(IndexJob).values(queued_at=now - 12 * MINUTE, due_at=due))
        await _write(session, page, f"c {due}")
        (job,) = await indexing.jobs(wiki.space.org_id)
        assert (job.queued_at, job.due_at) == (now - 12 * MINUTE, due)


async def test_the_vectors_lie_in_the_row(session: AsyncSession) -> None:
    """RC11-6: out of line, the exact search looks each vector up in TOAST."""
    storage = await session.scalar(
        text(
            "SELECT attstorage::text FROM pg_attribute"
            " WHERE attrelid = 'search_chunk'::regclass AND attname = 'embedding'"
        )
    )
    assert storage == "p"
