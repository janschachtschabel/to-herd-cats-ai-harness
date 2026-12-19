"""The semantic index's loop (plan M5 rest decisions 15, 17, task 11) on savepoints of
the test's connection with the stand-in model."""

import uuid

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search import model
from app.modules.search.chunk_models import IndexState
from app.modules.tickets.models import WorkItem
from tests.factories_conversion import converted, uploaded
from tests.factories_index import Indexing, indexing  # noqa: F401
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page
from tests.support.fake_embedder import vector

LONG = "\n\n".join(f"Absatz {i} über Urlaub und Anträge. " + "Wort " * 80 for i in range(12))


async def test_without_a_model_nothing_is_indexed(wiki: Wiki, indexing: Indexing) -> None:
    indexing.model = None
    await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="Text")
    assert await indexing.loop().round() is False
    assert await indexing.generations(wiki.space.org_id) == []
    assert await indexing.jobs(wiki.space.org_id) == []


async def test_the_first_generation_indexes_pages_tickets_and_files(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md=LONG)
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Drucker", description_md="Papierstau")
    file = await uploaded(wiki.editor, page, "notiz.txt", b"Notiz")
    await converted(session, file["id"], "Die Notiz zum Urlaub")
    await indexing.run()
    (generation,) = await indexing.generations(wiki.space.org_id)
    assert (generation.state, generation.model, generation.dimension) == (
        IndexState.READY,
        model.NAME,
        model.DIMENSION,
    )
    assert generation.jobs_done == generation.jobs_total >= 3
    chunks = await indexing.chunks(page["id"])
    assert len(chunks) > 1 and chunks[0].text.startswith("# Urlaub\n\n")
    assert [c.ordinal for c in chunks] == list(range(len(chunks)))
    assert chunks[0].embedding == pytest.approx(vector(chunks[0].text))
    assert chunks[0].source_version == page["version"]
    (one,) = await indexing.chunks(ticket["id"])
    assert one.text == "# Drucker\n\nPapierstau" and one.source_type == "ticket"
    (note,) = await indexing.chunks(file["id"])
    assert note.text == "# notiz.txt\n\nDie Notiz zum Urlaub" and note.source_type == "file"
    assert await indexing.jobs(wiki.space.org_id) == []
    assert all(n <= 64 for n, query in indexing.model.calls if not query)  # type: ignore[union-attr]


async def test_a_change_queues_the_source_again(wiki: Wiki, indexing: Indexing) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="alt")
    await indexing.run()
    r = await wiki.editor.patch(
        f"/api/pages/{page['id']}", json={"content_md": "neu", "version": page["version"]}
    )
    assert r.status_code == 200, r.text
    assert len(await indexing.jobs(wiki.space.org_id)) == 1
    await indexing.run()
    (chunk,) = await indexing.chunks(page["id"])
    assert chunk.text == "# Urlaub\n\nneu" and chunk.source_version == r.json()["version"]


async def test_a_deleted_source_takes_its_chunks_and_jobs(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Weg")
    await indexing.run()
    assert await indexing.chunks(ticket["id"])
    r = await wiki.editor.patch(
        f"/api/tickets/{ticket['number']}", json={"title": "Weg 2", "version": ticket["version"]}
    )
    assert r.status_code == 200, r.text
    await session.execute(delete(WorkItem).where(WorkItem.id == uuid.UUID(ticket["id"])))
    assert await indexing.chunks(ticket["id"]) == []
    assert await indexing.jobs(wiki.space.org_id) == []


async def test_a_trashed_page_loses_its_chunks_and_its_files_at_once(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Alt", content_md="Text")
    file = await uploaded(wiki.editor, page, "a.txt", b"a")
    await converted(session, file["id"], "Inhalt")
    await indexing.run()
    assert await indexing.chunks(page["id"]) and await indexing.chunks(file["id"])
    version = (await wiki.editor.get(f"/api/pages/{page['id']}")).json()["version"]
    r = await wiki.moderator.post(f"/api/pages/{page['id']}/trash", json={"version": version})
    assert r.status_code in (200, 204), r.text
    assert await indexing.chunks(page["id"]) == [] and await indexing.chunks(file["id"]) == []
    await indexing.run()
    assert indexing.outcomes[-2:] == ["removed", "removed"]
    assert await indexing.chunks(page["id"]) == [] and await indexing.chunks(file["id"]) == []
