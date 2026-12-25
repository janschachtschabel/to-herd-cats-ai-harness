"""What a round of the semantic index's loop does and leaves (review of M5 rest Task 11,
RA11-1, RA11-2, RA11-7..RA11-10), on savepoints of the test's connection. All of it
runs in one transaction, so PostgreSQL's `now()` stands still."""

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import indexer, model
from app.modules.search.chunk_models import EmbeddingIndex, IndexJob, IndexState, SearchChunk
from app.modules.search.index_repository import IndexRepository
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page
from app.worker import indexing as loop_module
from tests.factories_index import Indexing
from tests.factories_wiki import Wiki, new_page
from tests.support.fake_embedder import FakeEmbedder

MINUTE = timedelta(minutes=1)


async def _write(session: AsyncSession, page: dict[str, Any], text: str) -> None:
    await session.execute(
        update(Page).where(Page.id == uuid.UUID(page["id"])).values(content_md=text)
    )


async def _job(indexing: Indexing, wiki: Wiki) -> IndexJob:
    (job,) = await indexing.jobs(wiki.space.org_id)
    return job


async def _now(session: AsyncSession) -> datetime:
    now = await session.scalar(select(func.now()))
    assert now is not None
    return now


async def test_only_a_changed_text_raises_the_text_version(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    this = Page.id == uuid.UUID(page["id"])
    for values, expected in (
        ({"version": 9, "no_ai": True}, 1),
        ({"content_md": "a", "title": "Urlaub"}, 1),
        ({"content_md": "b"}, 2),
        ({"title": "Ferien"}, 3),
    ):
        await session.execute(update(Page).where(this).values(**values))
        assert await session.scalar(select(Page.text_version).where(this)) == expected


async def test_a_changed_text_rests_a_minute_and_at_most_ten(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, "b")
    job = await _job(indexing, wiki)
    assert (job.queued_at, job.due_at) == (now, now + MINUTE)
    # the first change long ago: the next one moves it on, but not past ten minutes
    for since, due in ((5, MINUTE), (9.5, MINUTE / 2)):
        await session.execute(
            update(IndexJob).values(queued_at=now - since * MINUTE, due_at=now - MINUTE / 6)
        )
        await _write(session, page, f"c{since}")
        assert (await _job(indexing, wiki)).due_at == now + due


async def test_a_lock_is_due_at_once_and_no_later_text_puts_it_off(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    now = await _now(session)
    await _write(session, page, "b")
    await session.execute(update(Page).where(Page.id == uuid.UUID(page["id"])).values(no_ai=True))
    assert await indexing.chunks(page["id"]) == []
    assert (await _job(indexing, wiki)).due_at == now
    await _write(session, page, "c")
    assert (await _job(indexing, wiki)).due_at == now


async def test_a_policy_that_still_allows_the_model_embeds_nothing_again(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    before = [c.id for c in await indexing.chunks(page["id"])]
    assert indexing.model is not None
    indexing.model.calls.clear()
    indexing.outcomes.clear()
    await session.execute(
        update(Space)
        .where(Space.id == wiki.space.id)
        .values(ai_policy="restricted", allowed_locations=["local"])
    )
    await indexing.run()
    assert set(indexing.outcomes) == {"unchanged"}
    assert indexing.model.calls == []
    assert [c.id for c in await indexing.chunks(page["id"])] == before


async def test_the_generation_in_use_is_kept_up_before_one_is_built(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    pages = [
        await new_page(wiki.editor, wiki.space_id, f"Seite {i}", content_md="a") for i in range(4)
    ]
    await indexing.run()
    org = wiki.space.org_id
    old = (await indexing.generations(org))[0].id
    # the rebuild's jobs have waited far longer than the change
    await indexer.start(session, org, model.NAME, indexing.clock.now() - timedelta(days=1))
    await _write(session, pages[0], "neu")
    monkeypatch.setattr(loop_module, "AT_ONCE", 1)
    assert await indexing.loop().round() is True
    texts = await session.scalars(select(SearchChunk.text).where(SearchChunk.index_id == old))
    assert "# Seite 0\n\nneu" in list(texts)


async def test_a_round_claims_a_job_only_when_its_turn_comes(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """RA11-9: sixteen leases taken at once ran out behind one long document."""
    for i in range(3):
        await new_page(wiki.editor, wiki.space_id, f"Seite {i}", content_md="a")
    leased: list[int] = []

    original = IndexRepository.job

    async def job(self: IndexRepository, *args: Any) -> Any:
        held = await self.session.scalar(
            select(func.count()).select_from(IndexJob).where(IndexJob.leased_until.is_not(None))
        )
        leased.append(int(held or 0))
        return await original(self, *args)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(IndexRepository, "job", job)
        await indexing.run()
    assert len(leased) >= 3 and set(leased) == {1}


async def test_a_job_whose_lease_ran_out_is_not_embedded(
    wiki: Wiki, indexing: Indexing, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    monkeypatch.setattr(loop_module, "LEASE", timedelta(0))
    monkeypatch.setattr(loop_module, "AT_ONCE", 1)
    await indexing.loop().round()
    assert indexing.outcomes == ["lost"]
    assert indexing.model is not None and indexing.model.calls == []
    assert await indexing.chunks(page["id"]) == []


async def test_a_long_document_renews_its_lease(wiki: Wiki, indexing: Indexing) -> None:
    """Each batch takes four minutes, the whole far longer than a lease."""

    class Slow(FakeEmbedder):
        def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
            indexing.clock.set(indexing.clock.now() + 4 * MINUTE)
            return super().embed(texts, query=query)

    indexing.model = Slow()
    long = "\n\n".join(f"Absatz {i}. " + "Wort " * 350 for i in range(40))
    page = await new_page(wiki.editor, wiki.space_id, "Lang", content_md=long)
    await indexing.run()
    assert len(indexing.model.calls) > 3
    assert "lost" not in indexing.outcomes and "changed" not in indexing.outcomes
    assert len(await indexing.chunks(page["id"])) >= 40


async def test_a_failing_write_counts_and_ends_no_round(
    wiki: Wiki, indexing: Indexing, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad = await new_page(wiki.editor, wiki.space_id, "Kaputt", content_md="a")
    good = await new_page(wiki.editor, wiki.space_id, "Heil", content_md="a")
    original = IndexRepository.replace_chunks

    async def replace(self: IndexRepository, job: Any, version: int, pieces: Any) -> None:
        if str(job.source_id) == bad["id"]:
            pieces = [("x" * 3_000, pieces[0][1])]  # the database refuses it
        await original(self, job, version, pieces)

    monkeypatch.setattr(IndexRepository, "replace_chunks", replace)
    await indexing.run()
    assert await indexing.chunks(good["id"])
    assert indexing.outcomes.count("retried") == 1
    job = await _job(indexing, wiki)
    assert (str(job.source_id), job.attempts, job.leased_until) == (bad["id"], 1, None)
    for _ in range(2):
        indexing.clock.set(indexing.clock.now() + 5 * MINUTE)
        await indexing.run()
    # given up by the generation being built, then due again in it (MC5-1)
    assert indexing.outcomes[-2:] == ["failed", "retried"]
    (generation,) = await indexing.generations(wiki.space.org_id)
    assert generation.state == IndexState.READY  # settled without it


async def test_a_generation_of_another_model_being_built_is_given_up(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """RA11-8: after a release with another model, "Neu indexieren" must not answer 409."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    await indexing.run()
    org = wiki.space.org_id
    await indexer.start(session, org, "another@1", indexing.clock.now())
    await indexer.start(session, org, model.NAME, indexing.clock.now())
    states = {g.generation: g.state for g in await indexing.generations(org)}
    assert states == {
        1: IndexState.READY, 2: IndexState.RETIRED, 3: IndexState.BUILDING,
    }  # fmt: skip
    await indexing.run()
    assert [(g.generation, g.state) for g in await indexing.generations(org)] == [
        (3, IndexState.READY)
    ]
    assert len(await indexing.chunks(page["id"])) == 1
    assert await indexing.jobs(org) == []


async def test_a_retired_generation_goes_in_batches_and_without_a_model(
    wiki: Wiki, indexing: Indexing, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    for i in range(3):
        await new_page(wiki.editor, wiki.space_id, f"Seite {i}", content_md="a")
    await indexing.run()
    org = wiki.space.org_id
    count = len(list(await session.scalars(select(SearchChunk.id))))
    await session.execute(update(EmbeddingIndex).values(state=IndexState.RETIRED))
    indexing.model = None
    monkeypatch.setattr(loop_module, "SWEEP_BATCH", 1)
    monkeypatch.setattr(loop_module, "SWEEPS", 1)
    assert await indexing.loop().round() is True
    assert len(list(await session.scalars(select(SearchChunk.id)))) == count - 1
    await indexing.run()
    assert await indexing.generations(org) == []


async def test_in_maintenance_a_round_does_nothing(wiki: Wiki, indexing: Indexing) -> None:
    await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    assert await indexing.loop(paused=lambda: True).round() is False
    assert await indexing.generations(wiki.space.org_id) == []


async def test_an_index_of_an_earlier_releases_model_is_replaced_by_itself(
    wiki: Wiki, indexing: Indexing
) -> None:
    """1.2.0 embedded with the full weights; the 8-bit ones make other vectors, so theirs
    never share a generation, and nobody has to press anything after the update."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    indexing.model = FakeEmbedder(name=model.EARLIER[0])
    await indexing.run()
    org = wiki.space.org_id
    assert [g.model for g in await indexing.generations(org)] == [model.EARLIER[0]]
    indexing.model = FakeEmbedder()
    await indexing.run()
    (now,) = await indexing.generations(org)
    assert (now.model, now.generation, now.state) == (model.NAME, 2, "ready")
    assert await indexing.chunks(page["id"])
    await indexing.run()
    assert len(await indexing.generations(org)) == 1  # once


async def test_an_index_of_a_model_nobody_knows_is_left_alone(
    wiki: Wiki, indexing: Indexing
) -> None:
    """Such as a later release's, in use beside this process while it rolls out."""
    await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="a")
    indexing.model = FakeEmbedder(name="later/model@1")
    await indexing.run()
    indexing.model = FakeEmbedder()
    await indexing.run()
    assert [g.model for g in await indexing.generations(wiki.space.org_id)] == ["later/model@1"]
