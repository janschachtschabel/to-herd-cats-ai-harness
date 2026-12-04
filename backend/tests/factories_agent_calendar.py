"""Calendars for the agents' calendar tools (plan M10 task 18): a tool's context in a
place with any agent, a team space with a calendar the agent reads, a person's own
event, and the tools' calls by name."""

import uuid
from dataclasses import dataclass
from typing import Any

from app.core.permissions import SpaceRole
from app.modules.agents.actor import Reads, run_actor
from app.modules.agents.models import Agent
from app.modules.agents.toolbox import calendar_free_time as free
from app.modules.agents.toolbox import calendar_reading as tools
from app.modules.agents.toolbox.base import RunRef, ToolContext
from app.modules.ai.models import DataLocation
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from app.runtime.loop import ToolResult
from tests.factories_agents import Bench
from tests.factories_calendar import new_calendar, new_event
from tests.factories_freebusy import personal_calendar
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace
from tests.test_run_scope_places import channel_in

# A week holding 23 November 2026, the factories' day.
WEEK = ("2026-11-22T00:00:00Z", "2026-11-29T00:00:00Z")


async def ctx_in(
    bench: Bench,
    conversation_id: object | None = None,
    *,
    agent: Agent | None = None,
    who: str = "alice",
    user: User | None = None,
) -> ToolContext:
    """A run's tool context: `who` (or `user`) asks `agent` (the bench's) in the
    conversation (Alice's DM with the bench's agent unless named)."""
    agent = agent or bench.agent
    user = user or bench.people.users[who]
    conversation = uuid.UUID(str(conversation_id or bench.dm_id))
    actor = await run_actor(bench.session, agent.org_id, user.id, agent.id, conversation)
    assert actor is not None
    ref = RunRef(uuid.uuid4(), agent.org_id, agent.id, user.id, conversation)
    location = DataLocation(bench.connection.data_location)
    return ToolContext(bench.session, actor, location, Reads(), ref)


@dataclass
class Team:
    space: Space
    calendar: dict[str, Any]


async def team(
    bench: Bench,
    make_space: MakeSpace,
    *,
    kind: SpaceKind = SpaceKind.TEAM,
    agent_joins: bool = True,
    members: tuple[str, ...] = ("alice",),
    name: str = "Team",
) -> Team:
    """A space where `members` are moderators (the first one makes its calendar) and the
    bench's agent a viewer (unless `agent_joins` is false)."""
    users = bench.people.users
    space = await make_space(kind, name=name, members=[(users[m], "moderator") for m in members])
    if agent_joins:
        await bench.join(space, SpaceRole.VIEWER)
    calendar = await new_calendar(getattr(bench.people, members[0]), space.id, f"{name} cal")
    return Team(space, calendar)


async def event_in(
    bench: Bench, calendar: dict[str, Any], who: str = "alice", **fields: Any
) -> str:
    made = await new_event(getattr(bench.people, who), calendar["id"], **fields)
    return str(made["id"])


async def invite_to(bench: Bench, event_id: str, by: str, *names: str) -> None:
    """`by` (who may write the event) invites the people `names`."""
    people = [person(bench.people.users[n]) for n in names]
    await invite(getattr(bench.people, by), {"id": event_id}, *people)


async def own_event(bench: Bench, who: str = "alice", **fields: Any) -> str:
    """An event in the person's own personal calendar."""
    client = getattr(bench.people, who)
    calendar = await personal_calendar(client, bench.session, bench.people.users[who])
    made = await new_event(client, calendar, **fields)
    return str(made["id"])


async def personal_channel(bench: Bench, who: str = "alice") -> uuid.UUID:
    """A channel in the person's personal space: a place there that is not her DM."""
    user = bench.people.users[who]
    space = await SpaceRepository(bench.session).get_personal(user.org_id, user.id)
    assert space is not None
    return (await channel_in(bench, space)).id


async def list_events(ctx: ToolContext, start: str = WEEK[0], end: str = WEEK[1]) -> ToolResult:
    args = tools.ListEventsArgs.model_validate({"start": start, "end": end})
    return await tools.list_events(ctx, args)


async def read_event(ctx: ToolContext, event_id: object) -> ToolResult:
    return await tools.read_event(ctx, tools.ReadEventArgs(event_id=uuid.UUID(str(event_id))))


async def list_calendars(ctx: ToolContext) -> ToolResult:
    return await tools.list_calendars(ctx, tools.ListCalendarsArgs())


async def find_free_time(ctx: ToolContext, *people: object, **fields: Any) -> ToolResult:
    body = {
        "people": [str(p) for p in people],
        "start": "2026-11-23T00:00:00Z",
        "end": "2026-11-24T00:00:00Z",
        "duration_minutes": 30,
        "time_zone": "Europe/Berlin",
        **fields,
    }
    return await free.find_free_time(ctx, free.FindFreeTimeArgs.model_validate(body))
