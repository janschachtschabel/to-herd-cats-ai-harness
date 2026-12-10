"""Plan M11 task 15a (decision 18): the system as a ticket's reporter. A ticket made
from outside (`tickets/intake.create_from_outside`, the mail intake's one way in) names
the system on every output that names a reporter, tells nobody as its reporter and is
nobody's own event."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.toolbox.reading import ReadTicketArgs, read_ticket
from app.modules.messaging.notification_models import Notification
from app.modules.spaces.models import Space, SpaceKind
from app.modules.tickets.intake import create_from_outside
from app.modules.tickets.models import WorkItem
from app.modules.users.models import User
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import mcp_on, new_token
from tests.factories_tools import tool_context
from tests.factories_writing import Work
from tests.ticket_thread_helpers import message_handlers, ticket_handlers, ticket_thread

SYSTEM = str(Principal.system().id)
OUTPUTS = ["single", "list", "board", "timeline", "read_ticket", "mcp"]


async def _outside(session: AsyncSession, space: Space, title: str = "Von draußen") -> WorkItem:
    ticket = await create_from_outside(
        session, space.org_id, space.id, title=title, description_md="Die Kundin schreibt."
    )
    await session.flush()
    return ticket


def _system(person: dict[str, Any]) -> None:
    assert person["type"] == "system"
    assert person["id"] == SYSTEM


async def _api(client: AsyncClient, session: AsyncSession, space: Space, output: str) -> None:
    ticket = await _outside(session, space)
    if output == "single":
        r = await client.get(f"/api/tickets/{ticket.number}")
        assert r.status_code == 200, r.text
        _system(r.json()["reporter"])
        assert r.json()["reporter"]["name"] is None
    elif output == "list":
        r = await client.get(f"/api/tickets?space_id={space.id}")
        assert r.status_code == 200, r.text
        (item,) = [i for i in r.json()["items"] if i["number"] == ticket.number]
        _system(item["reporter"])
    elif output == "board":
        r = await client.get(f"/api/spaces/{space.id}/board")
        assert r.status_code == 200, r.text
        items = [i for c in r.json()["columns"] for i in c["items"]]
        (item,) = [i for i in items if i["number"] == ticket.number]
        _system(item["reporter"])
    else:  # the timeline
        await ticket_handlers(session)
        thread = await ticket_thread(client, {"number": ticket.number})
        r = await client.get(f"/api/conversations/{thread['id']}/messages?limit=100")
        assert r.status_code == 200, r.text
        (entry,) = [
            m["system"]
            for m in r.json()["items"]
            if m["kind"] == "system" and m["system"]["key"] == "ticket.created"
        ]
        assert entry["actor"]["type"] == "system"
        assert entry["actor"]["id"] == SYSTEM


@pytest.mark.parametrize("output", OUTPUTS)
async def test_a_ticket_reported_by_the_system_shows_on_every_output(
    output: str,
    session: AsyncSession,
    make_space: MakeSpace,
    member: User,
    member_client: AsyncClient,
    owner: AsyncClient,
    connect: Connect,
    work: Work,
) -> None:
    if output == "read_ticket":
        ticket = await _outside(session, work.space)
        ctx = await tool_context(work.bench)
        result = await read_ticket(ctx, ReadTicketArgs(key=f"HC-{ticket.number}"))
        assert "reporter: system" in result.text
        return
    space = await make_space(SpaceKind.TEAM, "Eingang", [(member, SpaceRole.EDITOR)])
    if output != "mcp":
        await _api(member_client, session, space, output)
        return
    await mcp_on(owner)
    ticket = await _outside(session, space)
    token = await new_token(member_client)
    async with connect(token["secret"]) as client:
        text = text_of(await client.call_tool("read_ticket", {"key": f"HC-{ticket.number}"}))
    assert "reporter: system" in text


async def test_the_system_gets_no_notification_and_its_event_is_nobodys_own(
    session: AsyncSession, make_space: MakeSpace, member: User
) -> None:
    space = await make_space(SpaceKind.TEAM, "Eingang", [(member, SpaceRole.EDITOR)])
    ticket = await _outside(session, space)
    await ticket_handlers(session)
    await message_handlers(session)
    told = await session.scalars(
        select(Notification).where(Notification.user_id == Principal.system().id)
    )
    assert told.all() == []
    (event,) = (
        await session.scalars(
            select(EventOutbox).where(
                EventOutbox.type == "ticket.created",
                EventOutbox.payload["ticket_id"].astext == str(ticket.id),
            )
        )
    ).all()
    # Nobody's own: the system acted, in no run, so no own-effect rule applies to it.
    assert (event.actor_type, event.actor_id, event.run_id) == (
        "system",
        Principal.system().id,
        None,
    )
    assert ticket.reporter_type == "system"


async def test_a_title_the_table_refuses_is_a_value_error(
    session: AsyncSession, make_space: MakeSpace
) -> None:
    space = await make_space(SpaceKind.TEAM, "Eingang")
    for title in ("", "x" * 201, "a\x00b"):
        with pytest.raises(ValueError):
            await create_from_outside(
                session, space.org_id, space.id, title=title, description_md=""
            )
    with pytest.raises(ValueError):
        await create_from_outside(
            session, space.org_id, space.id, title="t", description_md="x" * 100_001
        )
    assert uuid.UUID(SYSTEM).int == 0
