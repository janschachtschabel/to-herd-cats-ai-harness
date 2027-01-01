"""Favourites and the names of what one opened last (spec 2027-01-01-schnellzugriff): one's
own alone, and only what one may read now, in spaces one belongs to."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.modules.audit.models import AuditLog
from app.modules.favorites import service
from app.modules.favorites.models import Favorite
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page, publish, wiki

__all__ = ["wiki"]

URL = "/api/favorites"
NAMED = "/api/quick-access"


async def _page(wiki: Wiki, title: str = "Urlaub") -> dict[str, Any]:
    return await publish(wiki.moderator, await new_page(wiki.moderator, wiki.space_id, title))


async def _titles(client: AsyncClient) -> list[str]:
    r = await client.get(URL)
    assert r.status_code == 200, r.text
    return [item["title"] for item in r.json()["items"]]


async def test_pages_and_tickets_are_kept_newest_first(wiki: Wiki) -> None:
    page = await _page(wiki)
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Drucker")
    for target in (f"page/{page['id']}", f"ticket/{ticket['id']}", f"page/{page['id']}"):
        assert (await wiki.viewer.put(f"{URL}/{target}")).status_code == 204

    found = (await wiki.viewer.get(URL, params={"limit": 1})).json()
    assert found["items"] == [
        {
            "kind": "ticket",
            "id": ticket["id"],
            "title": "Drucker",
            "number": ticket["number"],
            "space_id": wiki.space_id,
            "space_name": "Wiki",
        }
    ]
    rest = await wiki.viewer.get(URL, params={"limit": 1, "cursor": found["next_cursor"]})
    assert [(i["kind"], i["title"], i["number"]) for i in rest.json()["items"]] == [
        ("page", "Urlaub", None)
    ]
    assert rest.json()["next_cursor"] is None
    assert await _titles(wiki.editor) == []  # nobody else's

    for _ in range(2):  # what is not kept any more stays so
        assert (await wiki.viewer.delete(f"{URL}/page/{page['id']}")).status_code == 204
    assert await _titles(wiki.viewer) == ["Drucker"]


async def test_what_one_may_not_read_answers_like_an_unknown_id(wiki: Wiki) -> None:
    page = await _page(wiki)
    draft = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    ticket = await new_ticket(wiki.editor, wiki.space_id)
    refused = [
        await wiki.outsider.put(f"{URL}/page/{page['id']}"),
        await wiki.viewer.put(f"{URL}/page/{draft['id']}"),
        await wiki.viewer.put(f"{URL}/page/{uuid7()}"),
        await wiki.outsider.put(f"{URL}/ticket/{ticket['id']}"),
        await wiki.viewer.put(f"{URL}/ticket/{uuid7()}"),
        # An administrator reaches a space she is not in only by naming it.
        await wiki.admin.put(f"{URL}/page/{page['id']}"),
    ]
    assert {r.status_code for r in refused} == {404}
    assert {r.json()["error"]["code"] for r in refused} == {"favorites.not_found"}


async def test_a_favourite_hides_while_it_cannot_be_read_and_comes_back(wiki: Wiki) -> None:
    page = await _page(wiki)
    assert (await wiki.viewer.put(f"{URL}/page/{page['id']}")).status_code == 204
    gone = await wiki.moderator.post(f"/api/pages/{page['id']}/trash", json={"version": 2})
    assert gone.status_code == 204, gone.text
    assert await _titles(wiki.viewer) == []
    member = f"/api/spaces/{wiki.space_id}/members/user/{wiki.users['viewer'].id}"
    back = await wiki.moderator.post(f"/api/pages/{page['id']}/restore")
    assert back.status_code == 200, back.text
    assert await _titles(wiki.viewer) == ["Urlaub"]
    assert (await wiki.admin.delete(member)).status_code == 204
    assert await _titles(wiki.viewer) == []


async def test_at_most_so_many(wiki: Wiki, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "MAX_FAVORITES", 1)
    first, second = await _page(wiki, "Eins"), await _page(wiki, "Zwei")
    for _ in range(2):  # the same one again is no further one
        assert (await wiki.viewer.put(f"{URL}/page/{first['id']}")).status_code == 204
    full = await wiki.viewer.put(f"{URL}/page/{second['id']}")
    assert (full.status_code, full.json()["error"]["code"]) == (409, "favorites.limit")


async def test_names_of_what_was_opened_last(wiki: Wiki) -> None:
    page = await _page(wiki)
    draft = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    ticket = await new_ticket(wiki.editor, wiki.space_id, "Drucker")
    asked = {"page": [draft["id"], page["id"], str(uuid7())], "ticket": ticket["id"]}
    seen = (await wiki.viewer.get(NAMED, params=asked)).json()
    assert {(i["kind"], i["title"]) for i in seen} == {("page", "Urlaub"), ("ticket", "Drucker")}
    for client in (wiki.outsider, wiki.admin):
        assert (await client.get(NAMED, params=asked)).json() == []
    assert (await wiki.viewer.get(NAMED)).json() == []
    many = {"page": [str(uuid7()) for _ in range(21)]}
    assert (await wiki.viewer.get(NAMED, params=many)).status_code == 422


async def test_nothing_of_it_is_written_down_elsewhere(wiki: Wiki, session: AsyncSession) -> None:
    page = await _page(wiki)
    before = len(list(await session.scalars(select(AuditLog.id))))
    await wiki.viewer.put(f"{URL}/page/{page['id']}")
    await wiki.viewer.get(NAMED, params={"page": page["id"]})
    await wiki.viewer.delete(f"{URL}/page/{page['id']}")
    assert len(list(await session.scalars(select(AuditLog.id)))) == before
    assert list(await session.scalars(select(Favorite.id))) == []
