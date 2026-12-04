"""Plan M10 decision 21, task 20: the calendar over `/mcp`, read only, with a real MCP
client. `list_calendars`, `list_events` and `read_event` serve a token the calendars
of the spaces of its scope that its person belongs to (the lists' rule, never admin
power), without spaces the AI policy keeps from the data location of external
clients; private events are always busy, events the person only attends do not come
at all, mirrored (`external`) calendars never; no free time, no writing."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from mcp import Client
from mcp.shared.exceptions import MCPError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.spaces.models import SpaceKind
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import personal_calendar
from tests.factories_invitations import invite, person
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import mcp_on, new_token

NOT_FOUND = "Nothing found (or not readable)."
WINDOW = {
    "start": "2026-11-16T00:00:00Z",
    "end": "2026-12-21T00:00:00Z",
    "time_zone": "Europe/Berlin",
}
CALENDAR_TOOLS = {"list_calendars", "list_events", "read_event"}
NEVER = {"find_free_time", "propose_event", "create_event", "update_event", "invite_external"}


async def said(client: Client, name: str, args: dict[str, Any]) -> str:
    result = await client.call_tool(name, args)
    assert not result.is_error, text_of(result)
    return text_of(result)


async def read(client: Client, event: dict[str, Any]) -> str:
    return await said(client, "read_event", {"event_id": event["id"]})


async def events(client: Client, **args: Any) -> str:
    return await said(client, "list_events", {**WINDOW, **args})


async def test_a_token_lists_events_of_its_spaces_only(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    connect: Connect,
) -> None:
    mine = [(member, SpaceRole.MODERATOR)]
    a = await make_space(SpaceKind.TEAM, "Alpha", mine)
    b = await make_space(SpaceKind.TEAM, "Beta", mine)
    c = await make_space(SpaceKind.TEAM, "Gamma")  # not hers
    alpha = await new_calendar(member_client, a.id, "Alpha-Kalender")
    beta = await new_calendar(member_client, b.id, "Beta-Kalender")
    gamma = await new_calendar(owner, c.id, "Gamma-Kalender")
    shown = {
        "a": await new_event(member_client, alpha["id"], title="Alpha-Termin"),
        "b": await new_event(member_client, beta["id"], title="Beta-Termin"),
        "c": await new_event(owner, gamma["id"], title="Gamma-Termin"),
    }
    await mcp_on(owner)
    scoped = await new_token(member_client, space_ids=[str(a.id)])
    everywhere = await new_token(member_client)
    async with connect(scoped["secret"]) as client:
        calendars = await said(client, "list_calendars", {})
        listed = await events(client)
        beta_only = await events(client, calendar_id=beta["id"])
        found = {name: await read(client, event) for name, event in shown.items()}
        unknown = await said(client, "read_event", {"event_id": str(uuid.uuid4())})
    async with connect(everywhere["secret"]) as client:
        all_listed = await events(client)
        gamma_read = await read(client, shown["c"])

    assert "Alpha-Kalender" in calendars and str(alpha["id"]) in calendars
    assert "Beta-Kalender" not in calendars and "Gamma-Kalender" not in calendars
    assert "Alpha-Termin" in listed and "2026-11-23 10:00–11:00" in listed
    assert "Beta-Termin" not in listed and "Gamma-Termin" not in listed
    assert "Beta-Termin" not in beta_only and shown["b"]["id"] not in beta_only
    assert "title: Alpha-Termin" in found["a"]
    assert unknown == NOT_FOUND
    assert found["b"] == found["c"] == unknown  # exactly like an unknown id
    assert "Alpha-Termin" in all_listed and "Beta-Termin" in all_listed
    assert "Gamma-Termin" not in all_listed and gamma_read == NOT_FOUND


async def test_private_events_are_busy_and_attendee_only_events_are_absent(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    session: AsyncSession,
    connect: Connect,
) -> None:
    a = await make_space(SpaceKind.TEAM, "Alpha", [(member, SpaceRole.MODERATOR)])
    elsewhere = await make_space(SpaceKind.TEAM, "Fremd")
    alpha = await new_calendar(member_client, a.id, "Alpha-Kalender")
    foreign = await new_calendar(owner, elsewhere.id, "Fremd-Kalender")
    private = await new_event(
        member_client, alpha["id"], title="Arzt-Termin", description="Befund", visibility="private"
    )
    invited = await new_event(owner, foreign["id"], title="Einladung-Fremd")
    await invite(owner, invited, person(member))
    own = await personal_calendar(member_client, session, member)
    personal = await new_event(member_client, own, title="Eigenes-Notiz")
    await mcp_on(owner)
    token = await new_token(member_client)
    async with connect(token["secret"]) as client:
        listed = await events(client)
        private_read = await read(client, private)
        invited_read = await read(client, invited)
        personal_read = await read(client, personal)
        calendars = await said(client, "list_calendars", {})

    # her own private event too: always busy over `/mcp` (decision 21)
    assert f"busy 2026-11-23 10:00–11:00 event id={private['id']} (no details)" in listed
    assert private_read.startswith("busy 2026-11-23 10:00–11:00")
    for word in ("Arzt", "Befund"):
        assert word not in listed and word not in private_read
    # an event she only attends does not come at all
    assert invited["id"] not in listed and "Einladung" not in listed
    assert invited_read == NOT_FOUND and "Fremd" not in calendars
    # her personal space is a space of the token like any other (the lists' rule)
    assert "Eigenes-Notiz" in listed and "title: Eigenes-Notiz" in personal_read
    assert "(yours)" not in listed + personal_read + calendars


async def test_mirrored_calendars_are_not_served(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    session: AsyncSession,
    connect: Connect,
) -> None:
    a = await make_space(SpaceKind.TEAM, "Alpha", [(member, SpaceRole.MODERATOR)])
    made = {
        kind: await new_calendar(member_client, a.id, f"{kind.value}-Kalender")
        for kind in CalendarKind
    }
    shown = {
        kind: await new_event(member_client, calendar["id"], title=f"{kind.value}-Termin")
        for kind, calendar in made.items()
    }
    for kind, calendar in made.items():  # as a subscription and a link (task 13b) make them
        row = await session.get(Calendar, uuid.UUID(calendar["id"]))
        assert row is not None
        row.kind = kind
    await session.flush()
    await mcp_on(owner)
    token = await new_token(member_client)
    mirrored = made[CalendarKind.EXTERNAL]["id"]
    async with connect(token["secret"]) as client:
        calendars = await said(client, "list_calendars", {})
        listed = await events(client)
        named = await events(client, calendar_id=mirrored)
        found = {kind: await read(client, event) for kind, event in shown.items()}

    for kind in (CalendarKind.LOCAL, CalendarKind.SUBSCRIPTION):
        assert f"{kind.value}-Kalender" in calendars and f"{kind.value}-Termin" in listed
        assert f"title: {kind.value}-Termin" in found[kind]
    assert "external" not in calendars and mirrored not in calendars
    assert "external-Termin" not in listed and "external" not in named
    assert found[CalendarKind.EXTERNAL] == NOT_FOUND


async def test_an_admins_token_holds_only_calendars_of_their_own_spaces(
    owner: AsyncClient,
    owner_user: User,
    make_user: MakeUser,
    make_client: Any,
    make_space: MakeSpace,
    connect: Connect,
) -> None:
    moderator = await make_user()
    theirs = await make_space(SpaceKind.TEAM, "Fremdes Team", [(moderator, SpaceRole.MODERATOR)])
    ours = await make_space(SpaceKind.TEAM, "Eigenes Team", [(owner_user, SpaceRole.MODERATOR)])
    their_client = await logged_in(make_client, moderator)
    their_calendar = await new_calendar(their_client, theirs.id, "Fremd-Kalender")
    their_event = await new_event(their_client, their_calendar["id"], title="Fremd-Termin")
    private = await new_event(
        owner, (await new_calendar(owner, ours.id, "Eigen-Kalender"))["id"], visibility="private"
    )
    await mcp_on(owner)
    everywhere = await new_token(owner)
    named = await new_token(owner, space_ids=[str(theirs.id)])
    for token in (everywhere, named):
        async with connect(token["secret"]) as client:
            calendars = await said(client, "list_calendars", {})
            listed = await events(client)
            by_calendar = await events(client, calendar_id=their_calendar["id"])
            found = await read(client, their_event)
        assert "Fremd" not in calendars and their_calendar["id"] not in calendars
        assert "Fremd-Termin" not in listed and their_event["id"] not in listed + by_calendar
        assert found == NOT_FOUND
    async with connect(everywhere["secret"]) as client:
        assert (await read(client, private)).startswith("busy")  # no admin power either


async def test_free_time_and_every_calendar_write_are_not_offered(
    owner: AsyncClient, member_client: AsyncClient, connect: Connect
) -> None:
    await mcp_on(owner)
    for mode in ("read", "write"):
        token = await new_token(member_client, mode=mode)
        async with connect(token["secret"]) as client:
            offered = {tool.name: tool for tool in (await client.list_tools()).tools}
            with pytest.raises(MCPError):  # no such tool for it: a protocol error
                await client.call_tool("find_free_time", {"people": []})
        assert CALENDAR_TOOLS <= set(offered), mode
        assert not NEVER & set(offered), mode
        for name in CALENDAR_TOOLS:
            hints = offered[name].annotations
            assert hints is not None and hints.read_only_hint is True, name
