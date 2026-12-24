"""Converted files in the search (plan M5 rest, decision 9, task 5, review focus 1): a
word of a converted attachment's text finds the file, seen by the same rule as its page
(a draft only where she sees drafts, nothing in the trash, nothing of a space she does
not read), in the one ranking and cursor of every kind; with a tag filter no files; the
file name is not searched. The leak check runs once more with the page's filter taken
out and must then fail (the mutation probe)."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text, true
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, visible_space_ids
from app.core.permissions import SpaceRole
from app.core.principal import Principal, SystemRole
from app.modules.wiki import file_search_repository
from app.modules.wiki.file_search_repository import FileScope, FileSearchRepository
from tests.factories_conversion import converted, uploaded
from tests.factories_near import both_modes, hybrid, indexing, model_dir, model_loaded, search_mode
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page, publish

__all__ = ["hybrid", "indexing", "model_dir", "model_loaded", "search_mode"]
pytestmark = both_modes  # as full text alone, and combined with the index (M5 task 12)

WORD = "Pfefferminztee"


async def _search(client: AsyncClient, q: str, **params: Any) -> dict[str, Any]:
    r = await client.get("/api/search", params={"q": q, **params})
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


async def _files(client: AsyncClient, q: str, **params: Any) -> list[str]:
    items = (await _search(client, q, **params))["items"]
    return [hit["id"] for hit in items if hit["type"] == "file"]


async def _file(
    wiki: Wiki,
    session: AsyncSession,
    page: dict[str, Any],
    content: str,
    name: str = "notiz.txt",
    client: AsyncClient | None = None,
) -> dict[str, Any]:
    body = await uploaded(client or wiki.editor, page, name, content.encode())
    await converted(session, body["id"], content)
    return body


async def _published(wiki: Wiki, title: str, content: str = "") -> dict[str, Any]:
    page = await new_page(wiki.editor, wiki.space_id, title, content_md=content)
    return await publish(wiki.editor, page)


async def test_a_word_of_a_file_finds_the_file(wiki: Wiki, session: AsyncSession) -> None:
    page = await _published(wiki, "Küche")
    body = await _file(wiki, session, page, f"Im Schrank steht {WORD} für alle.")
    (hit,) = (await _search(wiki.viewer, WORD))["items"]
    assert {k: hit[k] for k in ("type", "id", "page_id", "page_title", "filename")} == {
        "type": "file",
        "id": body["id"],
        "page_id": page["id"],
        "page_title": "Küche",
        "filename": "notiz.txt",
    }
    assert hit["space_id"] == wiki.space_id and hit["space_name"] == "Wiki"
    assert f"⟦{WORD}⟧" in hit["snippet"] and hit["score"] > 0
    assert await _files(wiki.viewer, "Pfefferminztees") == [body["id"]]  # German stems


async def test_the_file_name_is_not_searched(wiki: Wiki, session: AsyncSession) -> None:
    page = await _published(wiki, "Küche")
    await _file(wiki, session, page, "Nur Inhalt.", name="Zitronenkuchen.txt")
    assert await _files(wiki.viewer, "Zitronenkuchen") == []


async def test_a_file_not_converted_is_not_found(wiki: Wiki, session: AsyncSession) -> None:
    page = await _published(wiki, "Küche")
    await uploaded(wiki.editor, page, "roh.txt", f"{WORD}\n".encode())  # queued only
    assert await _files(wiki.viewer, WORD) == []


async def test_only_a_prefix_is_searched_and_quoted(wiki: Wiki, session: AsyncSession) -> None:
    """Review M5 RA3-1: `search_tsv` covers the text's first `search_chars`; the
    snippet comes from the same prefix, never from the rest."""
    page = await _published(wiki, "Küche")
    body = await uploaded(wiki.editor, page, "lang.txt", b"x\n")
    content = f"Anfang {WORD}. " + "Mitte. " * 20 + "Kardamom am Ende."
    row = await converted(session, body["id"], content)
    row.search_chars = content.index("Mitte")
    await session.flush()
    assert await _files(wiki.viewer, WORD) == [body["id"]]
    assert await _files(wiki.viewer, "Kardamom") == []
    (hit,) = (await _search(wiki.viewer, WORD))["items"]
    assert "Kardamom" not in hit["snippet"] and "Mitte" not in hit["snippet"]


async def _leaks(wiki: Wiki, session: AsyncSession, make_space: MakeSpace) -> None:
    """A draft's file for a viewer, a trashed page's, another space's: none is found,
    not even by a named space; each is found by who may read its page."""
    draft = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    in_draft = await _file(wiki, session, draft, f"{WORD} im Entwurf")
    trashed = await _published(wiki, "Papierkorb")
    in_trash = await _file(wiki, session, trashed, f"{WORD} im Papierkorb")
    r = await wiki.moderator.post(
        f"/api/pages/{trashed['id']}/trash", json={"version": trashed["version"]}
    )
    assert r.status_code == 204, r.text
    secret = await make_space("team", "Geheim", members=[(wiki.users["admin"], SpaceRole.EDITOR)])
    secret_page = await new_page(wiki.admin, secret.id, "Geheim")
    secret_page = await publish(wiki.admin, secret_page)
    hidden = await _file(wiki, session, secret_page, f"{WORD} geheim", client=wiki.admin)
    shown = await _file(wiki, session, await _published(wiki, "Offen"), f"{WORD} offen")
    assert await _files(wiki.viewer, WORD) == [shown["id"]]
    assert await _files(wiki.outsider, WORD) == []
    assert set(await _files(wiki.editor, WORD)) == {shown["id"], in_draft["id"]}
    assert await _files(wiki.admin, WORD, space_id=str(secret.id)) == [hidden["id"]]
    r = await wiki.viewer.get("/api/search", params={"q": WORD, "space_id": str(secret.id)})
    assert r.status_code == 404
    assert in_trash["id"] not in await _files(wiki.admin, WORD)


async def test_a_file_is_seen_as_its_page_is(
    wiki: Wiki, session: AsyncSession, make_space: MakeSpace
) -> None:
    await _leaks(wiki, session, make_space)


async def test_the_leak_check_fails_without_the_pages_filter(
    wiki: Wiki, session: AsyncSession, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The mutation probe: with the page's sight taken out of the statement, the check
    above finds the leaks (so it would catch a lost filter)."""
    monkeypatch.setattr(file_search_repository, "page_seen", lambda *a, **k: true())
    with pytest.raises(AssertionError):
        await _leaks(wiki, session, make_space)


async def test_with_a_tag_no_file_is_found(wiki: Wiki, session: AsyncSession) -> None:
    page = await _published(wiki, "Küche")
    await _file(wiki, session, page, f"{WORD} im Schrank")
    r = await wiki.moderator.post("/api/tags", json={"name": "Küche", "space_id": wiki.space_id})
    assert r.status_code == 201, r.text
    assert await _files(wiki.viewer, WORD, tag=r.json()["id"]) == []
    assert await _files(wiki.viewer, WORD, types="file") != []
    assert await _files(wiki.viewer, WORD, types="page") == []


async def test_one_ranking_and_one_cursor_over_every_kind(
    wiki: Wiki, session: AsyncSession
) -> None:
    for n in range(3):
        page = await _published(wiki, f"Seite {n}", f"{WORD} auf der Seite {n}")
        await _file(wiki, session, page, f"{WORD} in Datei {n} " + f"{WORD} " * n)
        await new_ticket(wiki.editor, wiki.space_id, f"Ticket {n}", description_md=WORD)
    channel = await wiki.moderator.post(f"/api/spaces/{wiki.space_id}/channels", json={"name": "k"})
    assert channel.status_code == 201, channel.text
    posted = await wiki.moderator.post(
        f"/api/conversations/{channel.json()['id']}/messages", json={"body_md": WORD}
    )
    assert posted.status_code == 201, posted.text
    every = (await _search(wiki.editor, WORD, limit=50))["items"]
    assert {hit["type"] for hit in every} == {"page", "file", "ticket", "message"}
    keys = [(-hit["score"], hit["id"]) for hit in every]
    assert keys == sorted(keys)
    walked: list[str] = []
    cursor = None
    while True:
        params: dict[str, Any] = {"limit": 2, **({"cursor": cursor} if cursor else {})}
        body = await _search(wiki.editor, WORD, **params)
        walked += [hit["id"] for hit in body["items"]]
        cursor = body["next_cursor"]
        if cursor is None:
            break
    assert walked == [hit["id"] for hit in every]


async def test_the_search_uses_the_gin_index(wiki: Wiki, session: AsyncSession) -> None:
    """On analysed tables of 5,000 converted files on 500 pages, a rare word is found
    through `ix_attachment_conversion_search_tsv`, never by reading every row."""
    page = await _published(wiki, "Viele")
    body = await uploaded(wiki.editor, page, "vorlage.txt", b"x\n")
    for sql in (
        "CREATE TEMP TABLE many ON COMMIT DROP AS SELECT gen_random_uuid() AS id, n "
        "FROM generate_series(1, 500) n",
        "INSERT INTO page (space_id, parent_id, title, slug, path, sort_order, content_md, "
        "status, version, collab_generation, created_by_type, created_by_id, "
        "updated_by_type, updated_by_id, published_at, id, org_id, created_at, updated_at, "
        "no_ai) SELECT space_id, NULL, title || m.n, slug || m.n, path || m.n, m.n, '', "
        "status, 1, 1, created_by_type, created_by_id, updated_by_type, updated_by_id, "
        "published_at, m.id, org_id, created_at, updated_at, false FROM page, many m "
        "WHERE page.id = :page",
        "INSERT INTO attachment (id, org_id, space_id, page_id, filename, mime, size, "
        "sha256, storage_key, uploaded_by_type, uploaded_by_id, created_at, no_ai, "
        "version) SELECT gen_random_uuid(), a.org_id, a.space_id, m.id, 'f.txt', a.mime, "
        "a.size, a.sha256, a.storage_key, a.uploaded_by_type, a.uploaded_by_id, "
        "a.created_at, false, 1 FROM attachment a, many m, generate_series(1, 10) "
        "WHERE a.id = :id",
        "INSERT INTO attachment_conversion (attachment_id, org_id, state, markdown, "
        "search_chars, next_attempt_at, converted_at) SELECT a.id, a.org_id, 'done', "
        "repeat('Gewöhnlicher Text über Kaffee Nummer ' || n || '. ', 30), 1200, now(), "
        "now() FROM (SELECT id, org_id, row_number() OVER () AS n FROM attachment "
        "WHERE filename = 'f.txt') a",
        # what autovacuum does: the GIN index's pending list moved into the index
        "SELECT gin_clean_pending_list('ix_attachment_conversion_search_tsv')",
        "ANALYZE page",
        "ANALYZE attachment",
        "ANALYZE attachment_conversion",
    ):
        await session.execute(text(sql), {"page": page["id"], "id": body["id"]})
    viewer = await _actor(session, wiki, "viewer")
    scope = FileScope(viewer.org_id, visible_space_ids(viewer), draft_space_ids(viewer))
    stmt = FileSearchRepository(session, scope).ranked(WORD, space_id=None, ai=None)
    sql = stmt.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    plan = "\n".join((await session.execute(text(f"EXPLAIN {sql}"))).scalars().all())
    assert "ix_attachment_conversion_search_tsv" in plan, plan


async def _actor(session: AsyncSession, wiki: Wiki, name: str) -> Actor:
    user = wiki.users[name]
    return Actor(user.org_id, Principal.user(user.id), SystemRole(user.system_role), frozenset())
