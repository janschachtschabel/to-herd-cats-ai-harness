"""Review of M5 rest Task 11 (RA11-1, RA11-2): proofs on savepoints of the test's
connection. RA11-1 compares with the version of the text (ruling: a version of its own,
`text_version`), where the reviewer's proof compared with the row's, and also holds
that nothing is embedded again."""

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
    """Decision 18 counts a chunk only at the current version of the source's text.
    Publishing raises `page.version`, never `page.text_version`."""
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="Text")
    await indexing.run()
    embedded = len(indexing.model.calls)  # type: ignore[union-attr]
    r = await wiki.editor.post(
        f"/api/pages/{page['id']}/publish", json={"version": page["version"]}
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    now = await session.scalar(select(Page.text_version).where(Page.id == uuid.UUID(page["id"])))
    assert [c.source_version for c in await indexing.chunks(page["id"])] == [now]
    assert await indexing.jobs(wiki.space.org_id) == []
    assert len(indexing.model.calls) == embedded  # type: ignore[union-attr]


async def test_ra11_1_a_ticket_changing_priority_keeps_chunks_at_its_version(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Drucker", description_md="Stau")
    await indexing.run()
    embedded = len(indexing.model.calls)  # type: ignore[union-attr]
    r = await wiki.editor.patch(
        f"/api/tickets/{ticket['number']}",
        json={"priority": "urgent", "version": ticket["version"]},
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    now = await session.scalar(
        select(WorkItem.text_version).where(WorkItem.id == uuid.UUID(ticket["id"]))
    )
    assert [c.source_version for c in await indexing.chunks(ticket["id"])] == [now]
    assert await indexing.jobs(wiki.space.org_id) == []
    assert len(indexing.model.calls) == embedded  # type: ignore[union-attr]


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
    # the ticket's job waits, urgent still (as `IndexRepository.failed` leaves it)
    later = indexing.clock.now() + timedelta(hours=1)
    await session.execute(
        update(IndexJob)
        .where(IndexJob.source_id == uuid.UUID(ticket["id"]))
        .values(queued_at=later, due_at=later)
    )
    await indexing.run()
    assert len(await indexing.jobs(org)) == 1
    await session.execute(delete(WorkItem).where(WorkItem.id == uuid.UUID(ticket["id"])))
    assert await indexing.jobs(org) == []
    await indexing.run()
    assert [(g.generation, g.state) for g in await indexing.generations(org)] == [
        (2, IndexState.READY)
    ]
