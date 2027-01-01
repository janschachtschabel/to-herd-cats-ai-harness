"""Cards ordered by hand within a column (spec 2027-01-01-ticket-neben-dem-board): the
order belongs to the space's column and holds for everyone, under filters and in the
daily view; what comes into the column afterwards stands on top in the fixed order; the
ticket itself stays as it is."""

import asyncio
import base64
import json
import math
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.tickets.place_models import TicketPlace
from tests.factories import login
from tests.factories_tickets import Desk, new_ticket, patch, status_of
from tests.live_helpers import LiveServer, drain
from tests.live_people import Person, team_channel
from tests.real_db import MakeRealClient, RealDb

Ticket = dict[str, Any]


async def place(
    client: AsyncClient, ticket: Ticket, next_to: Ticket, side: str = "before", **other: Any
) -> Response:
    body = {
        "status_id": next_to["status"]["id"],
        "next_to": next_to["id"],
        "side": side,
        "version": ticket["version"],
        **other,
    }
    return await client.post(f"/api/tickets/{ticket['number']}/place", json=body)


async def placed(client: AsyncClient, *args: Any, **other: Any) -> Ticket:
    r = await place(client, *args, **other)
    assert r.status_code == 200, r.text
    ticket: Ticket = r.json()
    return ticket


async def titles(client: AsyncClient, space_id: str, category: str = "open", **params: Any) -> str:
    """A column's tickets, every page, as one word of their one-letter titles."""
    board = (await client.get(f"/api/spaces/{space_id}/board", params=params)).json()
    column = next(c for c in board["columns"] if c["status"]["category"] == category)
    items, cursor = column["items"], column["next_cursor"]
    while cursor:
        r = await client.get(
            f"/api/spaces/{space_id}/board/{column['status']['id']}",
            params={**params, "cursor": cursor},
        )
        assert r.status_code == 200, r.text
        items, cursor = items + r.json()["items"], r.json()["next_cursor"]
    return "".join(i["title"] for i in items)


async def ordered(client: AsyncClient, space_id: str) -> set[str]:
    board = (await client.get(f"/api/spaces/{space_id}/board")).json()
    return {c["status"]["category"] for c in board["columns"] if c["ordered"]}


@pytest.fixture
async def abcd(desk: Desk) -> list[Ticket]:
    return [await new_ticket(desk.editor, desk.space_id, t) for t in "abcd"]


async def test_a_card_is_laid_before_or_after_another(desk: Desk, abcd: list[Ticket]) -> None:
    a, b, c, d = abcd
    assert await ordered(desk.viewer, desk.space_id) == set()
    await placed(desk.editor, d, b)
    assert await titles(desk.viewer, desk.space_id) == "adbc"
    await placed(desk.editor2, a, c, "after")
    assert await titles(desk.viewer, desk.space_id) == "dbca"
    await placed(desk.editor, c, d)
    await placed(desk.editor, b, a, "after")
    assert await titles(desk.viewer, desk.space_id) == "cdab"
    assert await titles(desk.viewer, desk.space_id, limit=1) == "cdab"
    assert await ordered(desk.viewer, desk.space_id) == {"open"}


async def test_where_the_gap_has_run_out_the_column_is_counted_anew(
    desk: Desk, abcd: list[Ticket], session: AsyncSession
) -> None:
    a, b, c, d = abcd
    await placed(desk.editor, d, a)
    for ticket, rank in ((a, 1.0), (b, math.nextafter(1.0, 2.0))):
        await session.execute(
            update(TicketPlace).where(TicketPlace.ticket_id == ticket["id"]).values(rank=rank)
        )
    await session.execute(
        update(TicketPlace).where(TicketPlace.ticket_id == d["id"]).values(rank=0.5)
    )
    await placed(desk.editor, c, b)
    assert await titles(desk.viewer, desk.space_id) == "dacb"
    await placed(desk.editor, d, a, "after")
    assert await titles(desk.viewer, desk.space_id) == "adcb"


async def test_what_comes_later_stands_on_top(
    desk: Desk, abcd: list[Ticket], session: AsyncSession
) -> None:
    a, _b, c, _d = abcd
    await placed(desk.editor, c, a)
    await new_ticket(desk.editor, desk.space_id, "y")
    await new_ticket(desk.editor, desk.space_id, "z", priority="high")
    assert await titles(desk.viewer, desk.space_id) == "zycabd"
    assert await titles(desk.viewer, desk.space_id, limit=2) == "zycabd"
    # A card that left and came back is new to the column too (its status is younger).
    await session.execute(
        text("UPDATE work_item SET status_changed_at = now() + interval '1 s' WHERE title = 'd'")
    )
    assert await titles(desk.viewer, desk.space_id) == "zdycab"


async def test_beside_a_card_without_a_place_the_column_keeps_what_it_shows(
    desk: Desk, abcd: list[Ticket]
) -> None:
    a, b, c, _d = abcd
    await placed(desk.editor, c, a)
    await new_ticket(desk.editor, desk.space_id, "x")
    y = await new_ticket(desk.editor, desk.space_id, "y")
    assert await titles(desk.viewer, desk.space_id) == "xycabd"
    await placed(desk.editor, b, y)
    assert await titles(desk.viewer, desk.space_id) == "xbycad"


async def test_into_another_column_at_a_place(desk: Desk, abcd: list[Ticket]) -> None:
    a, b, c, _d = abcd
    active = await status_of(desk.viewer, desk.space_id, "active")
    await patch(desk.editor, a, status_id=active["id"])
    b = (await patch(desk.editor, b, status_id=active["id"])).json()
    moved = await placed(desk.editor, c, b)
    assert moved["status"]["id"] == active["id"] and moved["version"] == c["version"] + 1
    assert await titles(desk.viewer, desk.space_id, "active") == "acb"
    assert await titles(desk.viewer, desk.space_id) == "d"


async def test_ordering_leaves_the_ticket_and_its_thread_alone(
    desk: Desk, abcd: list[Ticket], session: AsyncSession
) -> None:
    a, _b, _c, d = abcd
    before = (await desk.viewer.get(f"/api/tickets/{d['number']}")).json()
    before_it = set(await session.scalars(select(EventOutbox.id)))
    await placed(desk.editor, d, a)
    assert before == (await desk.viewer.get(f"/api/tickets/{d['number']}")).json()
    events = list(
        await session.scalars(select(EventOutbox).where(EventOutbox.id.not_in(before_it)))
    )
    assert [(e.type, e.payload, str(e.space_id)) for e in events] == [
        ("ticket.ordered", {}, desk.space_id)
    ]


async def test_filters_and_the_daily_view_keep_the_order(desk: Desk) -> None:
    me = {"type": "user", "id": desk.id_of("editor")}
    a, _b, c = [await new_ticket(desk.editor, desk.space_id, t, assignee=me) for t in "abc"]
    await placed(desk.editor, c, a)
    assert await titles(desk.viewer, desk.space_id, assignee=me["id"], limit=1) == "cab"
    r = await desk.viewer.get(
        f"/api/spaces/{desk.space_id}/board", params={"group_by": "assignee", "limit": 2}
    )
    cell = next(c for c in r.json()["rows"][0]["cells"] if c["count"])
    assert [i["title"] for i in cell["items"]] == ["c", "a"]
    more = await desk.viewer.get(
        f"/api/spaces/{desk.space_id}/board/{cell['status_id']}",
        params={"assignee": me["id"], "cursor": cell["next_cursor"]},
    )
    assert [i["title"] for i in more.json()["items"]] == ["b"]


async def test_my_board_keeps_the_fixed_order(desk: Desk) -> None:
    me = {"type": "user", "id": desk.id_of("editor")}
    a, _b, c = [await new_ticket(desk.editor, desk.space_id, t, assignee=me) for t in "abc"]
    await placed(desk.editor, c, a)
    columns = (await desk.editor.get("/api/tickets/my-board")).json()["columns"]
    shown = next(c for c in columns if c["category"] == "open")["items"]
    assert [i["title"] for i in shown] == ["a", "b", "c"]


async def test_back_to_the_fixed_order(desk: Desk, abcd: list[Ticket]) -> None:
    a, _b, _c, d = abcd
    await placed(desk.editor, d, a)
    url = f"/api/spaces/{desk.space_id}/board/{a['status']['id']}/order"
    assert (await desk.viewer.delete(url)).status_code == 403
    assert (await desk.outsider.delete(url)).status_code == 404
    assert await titles(desk.viewer, desk.space_id) == "dabc"
    assert (await desk.editor.delete(url)).status_code == 204
    assert await titles(desk.viewer, desk.space_id) == "abcd"
    assert await ordered(desk.viewer, desk.space_id) == set()
    assert (await desk.editor.delete(url)).status_code == 204
    other = f"/api/spaces/{desk.space_id}/board/{desk.id_of('editor')}/order"
    r = await desk.editor.delete(other)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "ticket_status.not_found")


async def test_who_may_not_and_what_is_gone(desk: Desk, abcd: list[Ticket]) -> None:
    a, b, c, _d = abcd

    async def refused(client: AsyncClient, *args: Any, **other: Any) -> tuple[int, str]:
        r = await place(client, *args, **other)
        return r.status_code, r.json()["error"]["code"]

    assert (await refused(desk.viewer, a, b))[0] == 403
    assert await refused(desk.outsider, a, b) == (404, "ticket.not_found")
    assert await refused(desk.editor, a, b, version=9) == (409, "ticket.version_conflict")
    assert await refused(desk.editor, a, a) == (409, "ticket.place_gone")
    done = await status_of(desk.viewer, desk.space_id, "done")
    await patch(desk.editor, c, status_id=done["id"])
    assert await refused(desk.editor, a, c) == (409, "ticket.place_gone")
    # Nothing of a refused move stays: the card did not change its column either.
    assert await refused(desk.editor, a, b, status_id=done["id"]) == (409, "ticket.place_gone")
    assert await titles(desk.viewer, desk.space_id) == "abd"
    assert await refused(desk.editor, a, b, status_id=desk.id_of("editor")) == (
        422,
        "ticket.status_invalid",
    )


@pytest.mark.parametrize("values", [[1, 0, "2026-01-01"], [True, 0, "2026-01-01", 1]])
async def test_a_cursor_that_is_none(desk: Desk, abcd: list[Ticket], values: list[Any]) -> None:
    for raw in (values, [float("nan"), 0, "2026-01-01", 1], [-1, 0, "2026-01-01", 1]):
        cursor = base64.urlsafe_b64encode(json.dumps(raw).encode()).decode()
        url = f"/api/spaces/{desk.space_id}/board/{abcd[0]['status']['id']}"
        assert (await desk.viewer.get(url, params={"cursor": cursor})).status_code == 422


async def test_orders_at_once_and_a_status_that_changes_meanwhile(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    clients = [await make_real_client() for _ in range(6)]
    for client in clients:
        await login(client, real_db.owner_email)
    space = (await clients[0].post("/api/spaces", json={"name": "T", "kind": "team"})).json()["id"]
    tickets = [await new_ticket(clients[0], space, t) for t in "abcdef"]
    active = await status_of(clients[0], space, "active")
    answers = await asyncio.gather(
        *(place(c, t, tickets[0]) for c, t in zip(clients[:4], tickets[2:], strict=True)),
        clients[4].patch(
            f"/api/tickets/{tickets[1]['number']}",
            json={"version": 1, "status_id": active["id"]},
        ),
        clients[5].patch(f"/api/tickets/{tickets[0]['number']}", json={"version": 1, "title": "A"}),
    )
    assert {a.status_code for a in answers} == {200}
    shown = await titles(clients[0], space)
    assert sorted(shown) == sorted("Acdef") and shown[-1] == "A"
    async with real_db.database.session_factory() as session:
        ranks = list(await session.scalars(select(TicketPlace.rank)))
    assert len(ranks) == len(set(ranks))


async def test_an_order_reaches_who_looks_at_the_board(
    real_db: RealDb, live: LiveServer, pair: tuple[Person, Person]
) -> None:
    owner, member = pair
    space, _ = await team_channel(owner, member)
    a, b = [await new_ticket(owner.client, space, t) for t in "ab"]
    await drain(real_db.database)
    watching = await member.stream(real_db)
    await placed(owner.client, b, a)
    await drain(real_db.database)
    event = await watching.until_event("ticket.ordered")
    assert event.data == {"space_id": space}
    await watching.close()
