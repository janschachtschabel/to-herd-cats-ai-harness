"""Review of M5 rest Task 11 (RA11-1, RA11-2): proofs on savepoints of the test's
connection. Each fails now and should pass after a fix."""

import uuid
from datetime import timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import indexer, model
from app.modules.search.chunk_models import IndexJob, IndexState
from app.modules.tickets.models import WorkItem
from app.modules.wiki.models import Page
from tests.factories_index import Indexing
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page


async def test_ra11_1_a_published_page_keeps_chunks_at_its_version(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """Decision 18 counts a chunk only at the source's current version. Publishing
    raises `page.version` and no trigger queues the page: its chunks are stale for
    good, so the hybrid search of Task 12 would drop every published page."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="Text")
    await indexing.run()
    r = await wiki.editor.post(
        f"/api/pages/{page['id']}/publish", json={"version": page["version"]}
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    now = await session.scalar(select(Page.version).where(Page.id == uuid.UUID(page["id"])))
    assert [c.source_version for c in await indexing.chunks(page["id"])] == [now]


async def test_ra11_1_a_ticket_changing_priority_keeps_chunks_at_its_version(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Drucker", description_md="Stau")
    await indexing.run()
    r = await wiki.editor.patch(
        f"/api/tickets/{ticket['number']}",
        json={"priority": "urgent", "version": ticket["version"]},
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    now = await session.scalar(
        select(WorkItem.version).where(WorkItem.id == uuid.UUID(ticket["id"]))
    )
    assert [c.source_version for c in await indexing.chunks(ticket["id"])] == [now]


async def test_ra11_2_a_generation_whose_last_job_went_with_its_source_turns_ready(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """The delete trigger takes a source's job; when that was the building
    generation's last one nobody settles it: it builds for ever, the old one serves
    for ever, and "Neu indexieren" answers 409 for ever."""
    org = wiki.space.org_id
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Weg")
    await indexing.run()
    await indexer.start(session, org, model.NAME, indexing.clock.now())
    # the ticket's job waits (as after a failed embedding: due again later)
    await session.execute(
        update(IndexJob)
        .where(IndexJob.source_id == uuid.UUID(ticket["id"]))
        .values(due_at=indexing.clock.now() + timedelta(hours=1))
    )
    await indexing.run()
    assert len(await indexing.jobs(org)) == 1
    await session.execute(delete(WorkItem).where(WorkItem.id == uuid.UUID(ticket["id"])))
    assert await indexing.jobs(org) == []
    await indexing.run()
    assert [(g.generation, g.state) for g in await indexing.generations(org)] == [
        (2, IndexState.READY)
    ]
