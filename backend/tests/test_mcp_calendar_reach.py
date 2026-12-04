"""Plan M10 decision 21, task 20: how far the calendar's read tools reach over `/mcp`.
Spaces the AI policy keeps from the data location of external clients (the
organisation's MCP setting) hold no calendar for a token; an external agent's token
gets the read tools within its grants and reads only the calendars of its agent's
spaces."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.spaces.models import SpaceKind
from app.modules.users.models import User
from tests.factories_calendar import new_calendar, new_event
from tests.factories_external_agents import agent_token, make_external
from tests.factories_mcp_endpoint import Connect
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import mcp_on, new_token
from tests.factories_writing import Work
from tests.test_mcp_calendar_tools import CALENDAR_TOOLS, NOT_FOUND, events, read, said


async def test_policy_for_external_clients_hides_calendars(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    connect: Connect,
) -> None:
    mine = [(member, SpaceRole.MODERATOR)]
    spaces = {name: await make_space(SpaceKind.TEAM, f"Raum-{name}", mine) for name in POLICIES}
    shown = {}
    for name, space in spaces.items():
        calendar = await new_calendar(member_client, space.id, f"Kalender-{name}")
        shown[name] = await new_event(member_client, calendar["id"], title=f"Termin-{name}")
        space.ai_policy, locations = POLICIES[name]
        space.allowed_locations = locations
    await session.flush()
    await mcp_on(owner)
    token = await new_token(member_client)
    seen = {}
    for location in ("external", "eu"):
        await mcp_on(owner, data_location=location)
        async with connect(token["secret"]) as client:
            listed = await said(client, "list_calendars", {}) + await events(client)
            found = {name: await read(client, event) for name, event in shown.items()}
        seen[location] = {
            name: f"Kalender-{name}" in listed and f"Termin-{name}" in listed for name in POLICIES
        }
        for name in POLICIES:
            assert (found[name] == NOT_FOUND) is not seen[location][name], (location, name)

    assert seen["external"] == {"any": True, "eu": False, "none": False}
    assert seen["eu"] == {"any": True, "eu": True, "none": False}  # clients in the house


POLICIES: dict[str, tuple[AiPolicy, list[str]]] = {
    "any": (AiPolicy.ANY, []),
    "eu": (AiPolicy.RESTRICTED, [DataLocation.EU.value]),
    "none": (AiPolicy.NONE, []),
}


async def test_agent_tokens_get_the_read_tools_within_their_grants(
    work: Work, connect: Connect
) -> None:
    alice = work.bench.people.alice
    await mcp_on(work.admin)
    ours = await new_calendar(work.admin, work.space.id, "Werkstatt-Kalender")
    theirs = await new_calendar(work.admin, work.private.id, "Geheim-Kalender")
    open_event = await new_event(work.admin, ours["id"], title="Werkstatt-Termin")
    hidden = await new_event(alice, theirs["id"], title="Geheim-Termin")
    agent = await make_external(work, level=1)
    token = await agent_token(work.admin, agent, mode="read")
    async with connect(token["secret"]) as client:
        offered = {tool.name for tool in (await client.list_tools()).tools}
        calendars = await said(client, "list_calendars", {})
        listed = await events(client)
        hidden_read = await read(client, hidden)
        open_read = await read(client, open_event)
    assert CALENDAR_TOOLS <= offered
    assert "Werkstatt-Kalender" in calendars and "Geheim" not in calendars
    assert "Werkstatt-Termin" in listed and "Geheim-Termin" not in listed
    assert "title: Werkstatt-Termin" in open_read and hidden_read == NOT_FOUND

    url = f"/api/agents/{agent.id}/tools"
    version = (await work.admin.get(url)).json()["version"]
    body = {"tools": [{"tool": "list_events", "policy": "block"}], "version": version}
    assert (await work.admin.put(url, json=body)).status_code == 200
    async with connect(token["secret"]) as client:
        offered = {tool.name for tool in (await client.list_tools()).tools}
    assert offered >= CALENDAR_TOOLS - {"list_events"} and "list_events" not in offered
