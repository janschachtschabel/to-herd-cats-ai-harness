"""Second review of M5 rest Task 11 after its fix wave (RC11-<n>): proofs on savepoints
of the test's connection, where PostgreSQL's `now()` stands still (the loop's clock is an
hour ahead unless a test sets it)."""

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import indexer, model
from app.modules.search.chunk_models import IndexJob, IndexState
from app.modules.wiki.models import Page
from app.worker import indexing as loop_module
from tests.factories_index import Indexing
from tests.factories_wiki import Wiki, new_page

MINUTE = timedelta(minutes=1)


async def _now(session: AsyncSession) -> datetime:
    now = await session.scalar(select(func.now()))
    assert isinstance(now, datetime)
    return now


async def _write(session: AsyncSession, page: dict[str, Any], body: str) -> None:
    await session.execute(
        update(Page).where(Page.id == uuid.UUID(page["id"])).values(content_md=body)
    )


async def _begun(indexing: Indexing, session: AsyncSession, org: uuid.UUID) -> uuid.UUID:
    """A new generation beside the one in use, a job for every source; the worker's
    clock ten seconds after the database's: what rests for a minute is not due."""
    now = await _now(session)
    indexing.clock.set(now + MINUTE / 6)
    return (await indexer.start(session, org, model.NAME, now)).id


async def test_rc11_1_a_text_at_rest_does_not_keep_a_generation_from_its_end(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A changed text waits a minute (up to ten) in the generation being built as in the
    one in use. Where somebody is always writing somewhere such a job always exists, and
    a generation turns ready only without any: „Neu indexieren“ and the very first index
    do not end during working hours, although every seeded source is embedded."""
    pages = [await new_page(wiki.editor, wiki.space_id, t, content_md="a") for t in "XY"]
    await indexing.run()
    org = wiki.space.org_id
    building = await _begun(indexing, session, org)
    with monkeypatch.context() as patch:
        patch.setattr(loop_module, "AT_ONCE", 1)
        while len(left := {str(j.source_id) for j in await indexing.jobs(org)}) > 1:
            await indexing.loop().round()
    (done,) = [p for p in pages if p["id"] not in left][:1]
    await _write(session, done, "b")  # somebody writes, the build's last source waits
    await indexing.run()
    jobs = await indexing.jobs(org)
    assert {str(j.source_id) for j in jobs} == {done["id"]}  # nothing seeded is left
    (state,) = [g.state for g in await indexing.generations(org) if g.id == building]
    assert state == IndexState.READY


async def test_rc11_2_a_text_changed_while_a_generation_embeds_it_rests_too(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A seeded (urgent) job whose text changed while it was embedded comes again after
    five seconds and stays urgent: a page somebody types in is embedded without pause for
    the whole build, which cannot end either."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    org = wiki.space.org_id
    building = await _begun(indexing, session, org)
    await _typed_while_embedding(indexing, session, page, monkeypatch)
    (job,) = [j for j in await indexing.jobs(org) if j.index_id == building]
    assert job.due_at >= await _now(session) + MINUTE


async def test_rc11_2_ten_minutes_after_the_first_change_hold_over_a_changed_round(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`docs/AI.md`: "at most 10 minutes after the first change". A round that met a
    further change forgets when the first one was."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    org = wiki.space.org_id
    now = await _now(session)
    await _write(session, page, "b")
    first = now - 10 * MINUTE
    await session.execute(update(IndexJob).values(queued_at=first, due_at=now))
    indexing.clock.set(now + MINUTE / 6)
    await _typed_while_embedding(indexing, session, page, monkeypatch)
    (job,) = await indexing.jobs(org)
    assert job.queued_at == first


async def _typed_while_embedding(
    indexing: Indexing, session: AsyncSession, page: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """One round in which the page's text changes while the model works on it."""
    loop = indexing.loop()
    original = loop._embed  # noqa: SLF001 -- the moment between reading and writing

    async def embed(*args: Any) -> Any:
        vectors = await original(*args)
        await _write(session, page, f"weiter {uuid.uuid4()}")
        return vectors

    monkeypatch.setattr(loop, "_embed", embed)
    indexing.outcomes.clear()
    await loop.round()
    assert "changed" in indexing.outcomes


async def test_rc11_3_a_claim_leases_one_job_where_the_planner_expects_an_empty_table(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The job table is empty most of the time, so its statistics say so. PostgreSQL then
    plans `UPDATE … WHERE id IN (SELECT … LIMIT 1 FOR UPDATE SKIP LOCKED)` as a nested
    loop that runs the subquery once per row: every due job is leased, one is worked, the
    others wait out ten minutes with nobody working them."""
    pages = [await new_page(wiki.editor, wiki.space_id, f"S{i}", content_md="a") for i in range(15)]
    await indexing.run()
    await session.execute(text("DELETE FROM index_job"))
    await session.execute(text("ANALYZE index_job"))
    for i, page in enumerate(pages):
        await _write(session, page, "b")
        await session.execute(
            update(IndexJob)
            .where(IndexJob.source_id == uuid.UUID(page["id"]))
            .values(due_at=await _now(session) - (30 - i) * MINUTE)
        )
    monkeypatch.setattr(loop_module, "AT_ONCE", 1)
    indexing.outcomes.clear()
    await indexing.loop().round()
    assert indexing.outcomes == ["indexed"]
    jobs = await indexing.jobs(wiki.space.org_id)
    assert (len(jobs), sum(j.leased_until is not None for j in jobs)) == (14, 0)
