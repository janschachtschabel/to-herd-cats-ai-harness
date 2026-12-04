"""Review of plan M10 task 20 (the calendar over `/mcp`): what the task left stale
around the three new read tools (R20-1, R20-3) and how an agent token's reach reads
against `docs/MCP.md` (R20-4). R20-2 is proved in the frontend
(`features/tokens/explain.test.ts`)."""

import re
from pathlib import Path

from app.core.principal import Principal
from app.modules.mcp_tools.exposed import READ_TOOLS
from app.modules.spaces.repository import SpaceRepository
from tests.factories_calendar import new_calendar, new_event
from tests.factories_external_agents import agent_token, make_external
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_tokens import mcp_on
from tests.factories_writing import Work
from tests.test_mcp_calendar_tools import NOT_FOUND, events, said

REPO = Path(__file__).resolve().parents[2]
CALENDAR_TOOLS = ("list_calendars", "list_events", "read_event")


def test_the_browser_tests_expect_the_read_tools_a_token_is_offered() -> None:
    """R20-1: `e2e/tests/mcp-tokens.spec.mjs` compares `tools/list` of a read token
    with its own list by `toEqual`; the task added three tools and left the list."""
    spec = (REPO / "e2e" / "tests" / "mcp-tokens.spec.mjs").read_text()
    listed = re.search(r"const READ_TOOLS = \[(.*?)\];", spec, re.DOTALL)
    assert listed is not None
    assert "toEqual(READ_TOOLS)" in spec
    expected = sorted(re.findall(r'"([a-z_]+)"', listed.group(1)))
    assert expected == sorted(tool.name for tool in READ_TOOLS)


def test_a_client_from_outside_is_not_told_of_being_alone_with_the_person() -> None:
    """R20-3: `/mcp` sends the catalog's descriptions; two of them describe a run's
    place ("alone with the person", "her own ... only as busy"), which is not what a
    token gets (decision 21: no place; her personal calendar in full, her own private
    events busy)."""
    told = {tool.name: tool.spec.description for tool in READ_TOOLS}
    for name in CALENDAR_TOOLS:
        assert "alone with the person" not in told[name], name


async def test_an_agent_token_reads_calendars_only_where_its_person_is_a_member(
    work: Work, connect: Connect
) -> None:
    """R20-4 (passes; it pins what the code does): `docs/MCP.md` says an agent token
    reads the calendar "in den Bereichen des Agenten". Where the responsible person
    is an admin and no member, the token reads the space's pages (her admin right ∩
    the agent's membership) but none of its calendars (the lists' rule, never admin
    power): right by decision 21, not what the sentence says."""
    admin = work.bench.people.users["admin"]
    await mcp_on(work.admin)
    calendar = await new_calendar(work.admin, work.space.id, "Werkstatt-Kalender")
    event = await new_event(work.admin, calendar["id"], title="Werkstatt-Termin")
    page = await work.page()
    agent = await make_external(work, level=1, responsible_user_id=str(admin.id))
    await SpaceRepository(work.bench.session).remove_member(work.space.id, Principal.user(admin.id))
    await work.bench.session.flush()
    token = await agent_token(work.admin, agent, mode="read")
    async with connect(token["secret"]) as client:
        tree = await said(client, "list_tree", {})
        read = text_of(await client.call_tool("read_page", {"page_id": page}))
        calendars = await said(client, "list_calendars", {})
        listed = await events(client)
        found = await said(client, "read_event", {"event_id": event["id"]})
    assert "Werkstatt" in tree and "eins" in read  # the agent's space, by admin right
    assert calendars == NOT_FOUND and "Werkstatt-Termin" not in listed and found == NOT_FOUND
