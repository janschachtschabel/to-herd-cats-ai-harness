"""Watching pages (spec 2027-01-01-seitenbaum): one's own business alone, and a change of a
watched page told once until it was read."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.page_watch import service
from app.modules.page_watch.handlers import notify_on_page_watch
from app.modules.page_watch.models import PageWatch
from app.modules.wiki.models import Page
from tests.factories_wiki import Wiki, new_page, publish, wiki

__all__ = ["wiki"]


async def _page(wiki: Wiki, title: str = "Urlaub", parent: object | None = None) -> dict[str, Any]:
    made = await new_page(wiki.moderator, wiki.space_id, title, parent_id=parent)
    return await publish(wiki.moderator, made)


async def _watch(client: AsyncClient, page: dict[str, Any], *, below: bool = False) -> None:
    r = await client.put(f"/api/pages/{page['id']}/watch", json={"with_children": below})
    assert r.status_code == 204, r.text


async def _state(client: AsyncClient, page: dict[str, Any]) -> dict[str, Any]:
    r = await client.get(f"/api/pages/{page['id']}/watch")
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def _edit(client: AsyncClient, page: dict[str, Any], text: str) -> dict[str, Any]:
    now = (await client.get(f"/api/pages/{page['id']}")).json()
    body = {"content_md": text, "version": now["version"]}
    r = await client.patch(f"/api/pages/{page['id']}", json=body)
    assert r.status_code == 200, r.text
    edited: dict[str, Any] = r.json()
    return edited


async def _told(session: AsyncSession, *, again: bool = False) -> None:
    """The worker's handler, for every change of a page so far."""
    rows = await session.scalars(
        select(EventOutbox).where(EventOutbox.type == "page.changed").order_by(EventOutbox.id)
    )
    for row in list(rows):
        await notify_on_page_watch(session, Event.of(row))
        if again:
            await notify_on_page_watch(session, Event.of(row))
        row.type = "page.changed.told"
    await session.flush()


async def _entries(client: AsyncClient) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"include_done": True})
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == "page_watch"]


async def test_watching_is_ones_own_and_can_be_changed(wiki: Wiki, session: AsyncSession) -> None:
    page = await _page(wiki)
    off = {"watching": False, "with_children": False, "above": None}
    assert await _state(wiki.viewer, page) == off
    await _watch(wiki.viewer, page)
    await _watch(wiki.viewer, page, below=True)
    assert await _state(wiki.viewer, page) == {**off, "watching": True, "with_children": True}
    assert await _state(wiki.editor, page) == off

    for _ in range(2):
        assert (await wiki.viewer.delete(f"/api/pages/{page['id']}/watch")).status_code == 204
    assert await _state(wiki.viewer, page) == off
    written = await session.scalars(select(AuditLog.action))
    assert not [action for action in written if "watch" in action]


async def test_a_page_below_a_watched_one_names_it(wiki: Wiki) -> None:
    top = await _page(wiki, "Handbuch")
    below = await _page(wiki, "Reisen", top["id"])
    await _watch(wiki.viewer, top)
    assert (await _state(wiki.viewer, below))["above"] is None
    await _watch(wiki.viewer, top, below=True)
    assert (await _state(wiki.viewer, below))["above"] == {"id": top["id"], "title": "Handbuch"}


async def test_what_one_may_not_read_as_a_member_is_not_found(wiki: Wiki) -> None:
    page = await _page(wiki)
    draft = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    for client, target in (
        (wiki.outsider, page),
        (wiki.admin, page),
        (wiki.viewer, draft),
    ):
        url = f"/api/pages/{target['id']}/watch"
        r = await client.put(url, json={"with_children": False})
        assert (r.status_code, r.json()["error"]["code"]) == (404, "page.not_found")
        assert (await client.get(url)).status_code == 404


async def test_no_more_than_the_limit(wiki: Wiki, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "MAX_WATCHES", 1)
    first, second = await _page(wiki, "Eins"), await _page(wiki, "Zwei")
    await _watch(wiki.viewer, first)
    r = await wiki.viewer.put(f"/api/pages/{second['id']}/watch", json={"with_children": False})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "page_watch.limit")
    await _watch(wiki.viewer, first, below=True)  # changing one that stands is no new one


async def test_a_change_is_told_to_those_who_watch_but_not_to_its_author(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await _page(wiki)
    await _watch(wiki.viewer, page)
    await _watch(wiki.editor, page)
    await _told(session)  # published before anybody watched: still one entry each
    await _edit(wiki.editor, page, "30 Tage")
    await _told(session, again=True)

    [entry] = await _entries(wiki.viewer)
    assert entry["page"] == {
        "id": page["id"],
        "title": "Urlaub",
        "space_id": wiki.space_id,
        "space_name": "Wiki",
    }
    assert entry["author"]["name"] == "Wiki editor"
    assert entry["snippet"] == ""
    assert await _entries(wiki.moderator) == []


async def test_an_unread_entry_stays_the_one_a_read_one_comes_anew(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await _page(wiki)
    await _told(session)
    await _watch(wiki.viewer, page)
    await _edit(wiki.editor, page, "eins")
    await _told(session)
    [first] = await _entries(wiki.viewer)
    await _edit(wiki.editor, page, "zwei")
    await _told(session)
    assert [e["id"] for e in await _entries(wiki.viewer)] == [first["id"]]

    assert (await wiki.viewer.post(f"/api/activity/{first['id']}/done")).status_code == 204
    await _edit(wiki.editor, page, "drei")
    await _told(session, again=True)
    [anew] = await _entries(wiki.viewer)
    assert anew["id"] != first["id"]
    assert anew["read_at"] is None


async def test_a_change_of_ones_own_takes_the_entry_away(wiki: Wiki, session: AsyncSession) -> None:
    """The entry names who wrote last: it would tell her of herself, and she saw the page."""
    page = await _page(wiki)
    await _told(session)
    await _watch(wiki.viewer, page)
    await _watch(wiki.moderator, page)
    await _edit(wiki.editor, page, "eins")
    await _told(session)
    assert len(await _entries(wiki.moderator)) == 1

    await _edit(wiki.moderator, page, "zwei")
    await _told(session, again=True)
    assert await _entries(wiki.moderator) == []
    assert len(await _entries(wiki.viewer)) == 1
    left = select(EventOutbox.payload).where(EventOutbox.type == "activity.changed")
    assert len(list(await session.scalars(left))) == 1

    await _edit(wiki.editor, page, "drei")
    await _told(session)
    assert len(await _entries(wiki.moderator)) == 1


async def test_pages_below_are_told_only_where_asked_for(wiki: Wiki, session: AsyncSession) -> None:
    top = await _page(wiki, "100%")
    beside = await _page(wiki, "100% mehr")
    below = await _page(wiki, "Reisen", top["id"])
    await _watch(wiki.viewer, top, below=True)
    await _watch(wiki.editor2, top)
    await _told(session)
    found = {e["page"]["id"] for e in await _entries(wiki.viewer)}
    assert found == {top["id"], below["id"]}
    assert beside["id"] not in found
    assert [e["page"]["id"] for e in await _entries(wiki.editor2)] == [top["id"]]


async def test_drafts_trash_and_lost_sight_tell_nothing(wiki: Wiki, session: AsyncSession) -> None:
    page = await _page(wiki)
    await _told(session)
    for client in (wiki.viewer, wiki.editor2):
        await _watch(client, page)
    await _edit(wiki.editor, page, "neu")
    members = f"/api/spaces/{wiki.space_id}/members"
    gone = await wiki.admin.delete(f"{members}/user/{wiki.users['viewer'].id}")
    assert gone.status_code == 204, gone.text
    await _told(session)
    assert await _entries(wiki.viewer) == []
    assert len(await _entries(wiki.editor2)) == 1

    row = await session.get(Page, page["id"])
    assert row is not None
    trash = {"version": row.version}
    assert (
        await wiki.moderator.post(f"/api/pages/{page['id']}/trash", json=trash)
    ).status_code == 204
    assert await _entries(wiki.editor2) == []
    count = (await wiki.editor2.get("/api/activity/count")).json()
    assert count["open"] == 0


async def test_a_purged_page_takes_its_watches_along(wiki: Wiki, session: AsyncSession) -> None:
    page = await _page(wiki)
    await _watch(wiki.viewer, page)
    await session.execute(update(Page).where(Page.id == page["id"]).values(version=7))
    r = await wiki.moderator.post(f"/api/pages/{page['id']}/trash", json={"version": 7})
    assert r.status_code == 204, r.text
    r = await wiki.admin.delete(f"/api/pages/{page['id']}")
    assert r.status_code == 204, r.text
    assert list(await session.scalars(select(PageWatch.id))) == []
