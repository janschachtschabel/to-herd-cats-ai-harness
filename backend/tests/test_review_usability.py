"""Independent review of what was built after 1.6.0 (quick access, board beside a ticket,
page tree): each test states what did not hold before its fix."""

import asyncio
import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.favorites import service as favorites
from app.modules.messaging.notification_models import Notification
from app.modules.messaging.notification_repository import NotificationRepository
from app.modules.page_watch import service as watching
from app.modules.tickets.place_repository import PlaceRepository
from app.modules.wiki.service import PageService
from tests.factories import login
from tests.factories_tickets import new_ticket, status_of
from tests.factories_wiki import Wiki, new_page, publish, wiki
from tests.real_db import MakeRealClient, RealDb
from tests.test_page_watch import _edit, _entries, _told, _watch

__all__ = ["wiki"]


async def _pair(real_db: RealDb, make: MakeRealClient) -> tuple[AsyncClient, AsyncClient, str]:
    one, two = await make(), await make()
    for client in (one, two):
        await login(client, real_db.owner_email)
    made = await one.post("/api/spaces", json={"name": "T", "kind": "team"})
    return one, two, made.json()["id"]


@pytest.mark.parametrize("branch", [False, True])
async def test_a_lock_waits_while_a_page_is_made_from_the_template(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch, branch: bool
) -> None:
    one, two, space = await _pair(real_db, make_real_client)
    page = await new_page(one, space, "Vorlage", content_md="vertraulich")
    body = {"is_template": True, "version": page["version"]}
    page = (await one.put(f"/api/pages/{page['id']}/template", json=body)).json()
    create, others = PageService.create, []

    async def later(self: PageService, *args: Any, **kwargs: Any) -> Any:
        # The template was read: another person locks it now, and has to wait.
        lock = {"no_ai": True, "version": page["version"], "with_children": branch}
        others.append(asyncio.create_task(two.put(f"/api/pages/{page['id']}/ai-lock", json=lock)))
        done, _ = await asyncio.wait(others, timeout=0.3)
        assert not done
        return await create(self, *args, **kwargs)

    monkeypatch.setattr(PageService, "create", later)
    body = {"title": "Neu", "template_id": page["id"]}
    r = await one.post(f"/api/spaces/{space}/pages", json=body)
    assert (r.status_code, r.json()["content_md"]) == (201, "vertraulich"), r.text
    assert (await others[0]).status_code == 200  # after the page was made: for the next one
    monkeypatch.setattr(PageService, "create", create)
    r = await one.post(f"/api/spaces/{space}/pages", json={**body, "title": "Neuer"})
    assert r.json()["no_ai"] is True


async def test_the_card_beside_leaves_the_column_while_one_is_placed(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    one, two, space = await _pair(real_db, make_real_client)
    a, b = [await new_ticket(one, space, t) for t in "ab"]
    active = await status_of(one, space, "active")
    rank_of = PlaceRepository.rank_of

    async def later(self: PlaceRepository, *args: Any) -> Any:
        rank = await rank_of(self, *args)
        r = await two.patch(
            f"/api/tickets/{a['number']}", json={"version": 1, "status_id": active["id"]}
        )
        assert r.status_code == 200, r.text
        return rank

    monkeypatch.setattr(PlaceRepository, "rank_of", later)
    body = {"status_id": a["status"]["id"], "next_to": a["id"], "side": "before", "version": 1}
    r = await one.post(f"/api/tickets/{b['number']}/place", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "ticket.place_gone")


async def test_a_watched_page_names_who_changed_it_not_who_marked_it(
    wiki: Wiki, session: AsyncSession
) -> None:
    made = await new_page(wiki.moderator, wiki.space_id, "Urlaub")
    page = await publish(wiki.moderator, made)
    await _told(session)
    await _watch(wiki.viewer, page)
    edited = await _edit(wiki.editor, page, "neu")
    await _told(session)
    [entry] = await _entries(wiki.viewer)
    author = entry["author"]["id"]
    lock = {"no_ai": True, "version": edited["version"]}
    r = await wiki.moderator.put(f"/api/pages/{page['id']}/ai-lock", json=lock)
    assert r.status_code == 200, r.text
    await _told(session)
    [entry] = await _entries(wiki.viewer)
    assert entry["author"]["id"] == author


async def test_an_entry_never_names_its_own_reader(wiki: Wiki, session: AsyncSession) -> None:
    made = await new_page(wiki.moderator, wiki.space_id, "Urlaub")
    page = await publish(wiki.moderator, made)
    await _told(session)
    await _watch(wiki.moderator, page)
    edited = await _edit(wiki.editor, page, "neu")
    await _told(session)
    me = (await wiki.moderator.get("/api/auth/me")).json()["user"]["id"]
    body = {"is_template": True, "version": edited["version"]}
    r = await wiki.moderator.put(f"/api/pages/{page['id']}/template", json=body)
    assert r.status_code == 200, r.text
    await _told(session)
    assert me not in [entry["author"]["id"] for entry in await _entries(wiki.moderator)]


async def test_moving_a_page_back_leaves_the_lock_it_came_to(wiki: Wiki) -> None:
    """Lifting a lock is always somebody's own step; the notice says so."""
    closed = await new_page(wiki.editor, wiki.space_id, "Personal")
    lock = {"no_ai": True, "version": closed["version"]}
    await wiki.moderator.put(f"/api/pages/{closed['id']}/ai-lock", json=lock)
    page = await new_page(wiki.editor, wiki.space_id, "Handbuch")
    for parent, position in ((closed["id"], 0), (None, 1)):  # the drop, then "undo"
        now = (await wiki.editor.get(f"/api/pages/{page['id']}")).json()
        body = {"parent_id": parent, "position": position, "version": now["version"]}
        r = await wiki.editor.post(f"/api/pages/{page['id']}/move", json=body)
        assert r.status_code == 200, r.text
    assert r.json()["no_ai"] is True


async def test_ones_own_change_takes_the_entry_away_when_the_worker_is_late(
    wiki: Wiki, session: AsyncSession
) -> None:
    made = await new_page(wiki.moderator, wiki.space_id, "Urlaub")
    page = await publish(wiki.moderator, made)
    await _told(session)
    await _watch(wiki.moderator, page)
    await _edit(wiki.editor, page, "neu")
    await _edit(wiki.moderator, page, "noch neuer")
    await _told(session)  # both changes only now
    assert await _entries(wiki.moderator) == []


async def test_what_one_cannot_see_does_not_fill_the_favourites(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(favorites, "MAX_FAVORITES", 1)
    gone, page = [
        await publish(wiki.moderator, await new_page(wiki.moderator, wiki.space_id, title))
        for title in ("Alt", "Neu")
    ]
    assert (await wiki.viewer.put(f"/api/favorites/page/{gone['id']}")).status_code == 204
    r = await wiki.moderator.post(
        f"/api/pages/{gone['id']}/trash", json={"version": gone["version"]}
    )
    assert r.status_code == 204, r.text
    assert (await wiki.viewer.get("/api/favorites")).json()["items"] == []
    r = await wiki.viewer.put(f"/api/favorites/page/{page['id']}")
    assert r.status_code == 204, r.text


async def test_what_one_cannot_see_does_not_fill_the_watched_pages(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(watching, "MAX_WATCHES", 1)
    gone, page, more = [
        await publish(wiki.moderator, await new_page(wiki.moderator, wiki.space_id, title))
        for title in ("Alt", "Neu", "Mehr")
    ]
    await _watch(wiki.viewer, gone)
    r = await wiki.moderator.post(
        f"/api/pages/{gone['id']}/trash", json={"version": gone["version"]}
    )
    assert r.status_code == 204, r.text
    await _watch(wiki.viewer, page)
    r = await wiki.viewer.put(f"/api/pages/{more['id']}/watch", json={"with_children": False})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "page_watch.limit")


async def test_an_unread_entry_names_who_changed_the_page_last(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await publish(wiki.moderator, await new_page(wiki.moderator, wiki.space_id, "Urlaub"))
    await _told(session)
    await _watch(wiki.viewer, page)
    names = []
    for client in (wiki.editor, wiki.moderator):
        await _edit(client, page, f"neu {len(names)}")
        await _told(session)
        [entry] = await _entries(wiki.viewer)
        names.append(entry["author"]["id"])
    me = [(await c.get("/api/auth/me")).json()["user"]["id"] for c in (wiki.editor, wiki.moderator)]
    assert names == me


async def test_a_change_handled_late_does_not_take_the_name_of_a_later_one(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await publish(wiki.moderator, await new_page(wiki.moderator, wiki.space_id, "Urlaub"))
    await _told(session)
    await _watch(wiki.viewer, page)
    await _edit(wiki.editor, page, "neu")
    await _told(session)
    viewer, editor, moderator = [
        uuid.UUID((await c.get("/api/auth/me")).json()["user"]["id"])
        for c in (wiki.viewer, wiki.editor, wiki.moderator)
    ]
    about = Notification.page_id == uuid.UUID(page["id"])
    entry = (await session.scalars(select(Notification).where(about))).one()
    repo, page_id, first = (
        NotificationRepository(session, entry.org_id),
        uuid.UUID(page["id"]),
        entry.created_at,
    )
    for who, seconds in ((moderator, 3), (editor, 2)):
        at = first + timedelta(seconds=seconds)
        await repo.renew_about_page([viewer], page_id, Principal.user(who), at)
    [shown] = await _entries(wiki.viewer)
    assert shown["author"]["id"] == str(moderator)
    # Her own change before the last one, handled late too, does not take the entry away.
    own = first + timedelta(seconds=2.5)
    assert not await repo.drop_about_page(viewer, page_id, own)
    assert len(await _entries(wiki.viewer)) == 1
    assert await repo.drop_about_page(viewer, page_id, first + timedelta(seconds=4))
