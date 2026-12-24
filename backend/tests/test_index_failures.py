"""Sources the semantic index could not take up (module review C of M5 rest, MC5-1): a
generation is built only as far as its sources got in, and none is lost for a fault that
passes."""

import logging
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search.chunk_models import IndexJob, IndexState
from app.modules.search.index_repository import IndexRepository
from app.modules.wiki.models import Page
from tests.factories_index import Indexing, indexing, model_dir
from tests.factories_wiki import Wiki, new_page

__all__ = ["indexing", "model_dir"]

URL = "/api/ai/embedding-index"
MINUTE = timedelta(minutes=1)


async def _pages(wiki: Wiki, count: int) -> list[str]:
    return [
        str((await new_page(wiki.editor, wiki.space_id, f"Seite {i}", content_md="Urlaub"))["id"])
        for i in range(count)
    ]


async def _fail_for_good(indexing: Indexing) -> None:
    """The model fails until every job due had its third failure, then works again."""
    assert indexing.model is not None
    indexing.model.fail = True
    for _ in range(3):
        await indexing.run()
        indexing.clock.advance(2 * MINUTE)
    indexing.model.fail = False


@pytest.fixture
def refused(monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """Ids of sources whose chunks the database refuses."""
    ids: set[str] = set()
    original = IndexRepository.replace_chunks

    async def replace(self: IndexRepository, job: Any, version: int, pieces: Any) -> None:
        if str(job.source_id) in ids:
            pieces = [("x" * 3_000, pieces[0][1])]
        await original(self, job, version, pieces)

    monkeypatch.setattr(IndexRepository, "replace_chunks", replace)
    return ids


async def _give_up(indexing: Indexing) -> None:
    for _ in range(3):
        await indexing.run()
        indexing.clock.advance(2 * MINUTE)


async def test_a_failed_rebuild_says_so_and_may_start_anew(
    wiki: Wiki, indexing: Indexing, model_dir: Path
) -> None:
    pages = await _pages(wiki, 3)
    await indexing.run()
    assert (await wiki.admin.post(URL)).status_code == 202
    await _fail_for_good(indexing)
    await indexing.run()
    ready, failed = (await wiki.admin.get(URL)).json()["generations"]
    assert (ready["generation"], ready["state"], ready["jobs_failed"]) == (1, "ready", 0)
    assert (failed["generation"], failed["state"]) == (2, "failed")
    assert failed["jobs_failed"] == failed["jobs_total"] >= 3 and failed["jobs_done"] == 0

    r = await wiki.admin.post(URL)
    assert r.status_code == 202, r.text
    assert [(g["generation"], g["state"]) for g in r.json()["generations"]] == [
        (1, "ready"),
        (3, "building"),
    ]
    await indexing.run()
    (now,) = (await wiki.admin.get(URL)).json()["generations"]
    assert (now["generation"], now["state"], now["jobs_failed"]) == (3, "ready", 0)
    for page in pages:
        assert len(await indexing.chunks(page)) == 1


async def test_a_first_generation_that_failed_never_turns_ready_empty(
    wiki: Wiki, indexing: Indexing, model_dir: Path
) -> None:
    """One source alone too: within the share that may fail, and yet all there is."""
    await _pages(wiki, 1)
    await _fail_for_good(indexing)
    await indexing.run()
    (only,) = await indexing.generations(wiki.space.org_id)
    assert only.state == IndexState.BUILDING
    state = (await wiki.admin.get(URL)).json()
    assert state["semantic"] is False and state["generations"][0]["state"] == "failed"


async def test_a_source_that_fails_does_not_hold_up_the_others_and_is_tried_again(
    wiki: Wiki, indexing: Indexing, model_dir: Path, refused: set[str]
) -> None:
    pages = await _pages(wiki, 3)
    await indexing.run()
    refused.add(pages[0])
    assert (await wiki.admin.post(URL)).status_code == 202
    await _give_up(indexing)
    (ready,) = (await wiki.admin.get(URL)).json()["generations"]
    assert (ready["generation"], ready["state"], ready["jobs_failed"]) == (2, "ready", 1)
    assert ready["jobs_done"] == ready["jobs_total"] - 1
    refused.clear()
    indexing.clock.advance(timedelta(hours=1))
    await indexing.run()
    assert len(await indexing.chunks(pages[0])) == 1
    assert await indexing.jobs(wiki.space.org_id) == []


async def test_two_failed_sources_of_few_hold_the_switch(
    wiki: Wiki, indexing: Indexing, model_dir: Path, refused: set[str], session: AsyncSession
) -> None:
    """More than one source and more than one in a hundred; a new text is a new try."""
    pages = await _pages(wiki, 3)
    await indexing.run()
    refused.update(pages[:2])
    assert (await wiki.admin.post(URL)).status_code == 202
    await _give_up(indexing)
    states = [g["state"] for g in (await wiki.admin.get(URL)).json()["generations"]]
    assert states == ["ready", "failed"]
    refused.clear()
    await session.execute(
        update(Page).where(Page.id == uuid.UUID(pages[0])).values(content_md="Neu")
    )
    indexing.clock.advance(2 * MINUTE)
    await indexing.run()
    (ready,) = await indexing.generations(wiki.space.org_id)
    assert (ready.generation, ready.state) == (2, IndexState.READY)
    for page in pages:
        assert len(await indexing.chunks(page)) == 1


async def test_in_the_index_in_use_a_source_is_tried_for_a_day_then_dropped(
    wiki: Wiki,
    indexing: Indexing,
    refused: set[str],
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
) -> None:
    (page,) = await _pages(wiki, 1)
    await indexing.run()
    refused.add(page)
    await session.execute(
        update(Page).where(Page.id == uuid.UUID(page)).values(content_md="Geheim")
    )
    waits = []
    with caplog.at_level(logging.INFO):
        for attempt in range(1, 25):
            indexing.outcomes.clear()
            await indexing.run()
            jobs: list[IndexJob] = await indexing.jobs(wiki.space.org_id)
            if attempt == 24:
                break
            assert indexing.outcomes == ["retried"]
            assert jobs[0].attempts == attempt
            waits.append(jobs[0].due_at - indexing.clock.now())
            indexing.clock.set(jobs[0].due_at)
    assert waits[:4] == [MINUTE, 2 * MINUTE, timedelta(hours=1), timedelta(hours=1)]
    assert set(waits[2:]) == {timedelta(hours=1)}
    assert (jobs, indexing.outcomes) == ([], ["failed"])
    (dropped,) = [r for r in caplog.records if r.message == "index.source_dropped"]
    assert dropped.__dict__["source_id"] == page and "Geheim" not in caplog.text
