"""Decision 15 as a table of cases (plan M5 rest, task 11): what the index holds for a
space's AI policy and the locks. Drafts are indexed; the query decides who sees them."""

from typing import Any

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from tests.factories_conversion import converted, uploaded
from tests.factories_index import Indexing, indexing  # noqa: F401
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page

POLICIES: list[tuple[str, list[str], bool]] = [
    ("any", [], True),
    ("restricted", ["local"], True),
    ("restricted", ["eu", "local"], True),
    ("restricted", ["eu"], False),
    ("restricted", ["eu", "external"], False),
    ("none", [], False),
]


async def _sources(wiki: Wiki, session: AsyncSession) -> dict[str, Any]:
    page = await new_page(wiki.editor, wiki.space_id, "Seite", content_md="Text")
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Ticket")
    file = await uploaded(wiki.editor, page, "f.txt", b"f")
    await converted(session, file["id"], "Inhalt")
    return {"page": page, "ticket": ticket, "file": file}


async def _policy(session: AsyncSession, wiki: Wiki, policy: str, locations: list[str]) -> None:
    await session.execute(
        update(Space)
        .where(Space.id == wiki.space.id)
        .values(ai_policy=policy, allowed_locations=locations)
    )


@pytest.mark.parametrize(("policy", "locations", "indexed"), POLICIES)
async def test_the_space_policy_decides(
    wiki: Wiki,
    indexing: Indexing,
    session: AsyncSession,
    policy: str,
    locations: list[str],
    indexed: bool,
) -> None:
    await _policy(session, wiki, policy, locations)
    sources = await _sources(wiki, session)
    await indexing.run()
    for name, source in sources.items():
        assert bool(await indexing.chunks(source["id"])) is indexed, name


async def test_a_policy_change_takes_and_brings_back_the_chunks(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    sources = await _sources(wiki, session)
    await indexing.run()
    await _policy(session, wiki, "none", [])
    assert len(await indexing.jobs(wiki.space.org_id)) == 3  # through jobs (decision 15)
    await indexing.run()
    assert indexing.outcomes[-3:] == ["removed"] * 3
    for source in sources.values():
        assert await indexing.chunks(source["id"]) == []
    await _policy(session, wiki, "restricted", ["local"])
    await indexing.run()
    for source in sources.values():
        assert await indexing.chunks(source["id"])


async def test_a_locked_page_loses_its_chunks_and_its_files_in_the_same_transaction(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    sources = await _sources(wiki, session)
    await indexing.run()
    page = (await wiki.editor.get(f"/api/pages/{sources['page']['id']}")).json()
    r = await wiki.moderator.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text
    assert await indexing.chunks(page["id"]) == []
    assert await indexing.chunks(sources["file"]["id"]) == []
    assert await indexing.chunks(sources["ticket"]["id"])
    await indexing.run()
    assert (
        await indexing.chunks(page["id"]) == []
        and await indexing.chunks(sources["file"]["id"]) == []
    )
    r = await wiki.moderator.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": False, "version": r.json()["version"]}
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    assert await indexing.chunks(page["id"]) and await indexing.chunks(sources["file"]["id"])


async def test_a_locked_file_loses_its_chunks_alone(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    sources = await _sources(wiki, session)
    await indexing.run()
    file = sources["file"]
    r = await wiki.moderator.put(
        f"/api/attachments/{file['id']}/ai-lock", json={"no_ai": True, "version": file["version"]}
    )
    assert r.status_code == 200, r.text
    assert await indexing.chunks(file["id"]) == []
    await indexing.run()
    assert await indexing.chunks(file["id"]) == []
    assert await indexing.chunks(sources["page"]["id"])


async def test_a_draft_is_indexed(wiki: Wiki, indexing: Indexing) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Entwurf", content_md="noch geheim")
    assert page["status"] == "draft"
    await indexing.run()
    assert await indexing.chunks(page["id"])


async def test_a_file_not_converted_has_no_chunks(wiki: Wiki, indexing: Indexing) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Seite")
    file = await uploaded(wiki.editor, page, "f.txt", b"f")
    await indexing.run()
    assert await indexing.chunks(file["id"]) == []
