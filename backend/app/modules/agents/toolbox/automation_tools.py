"""Automatic tasks in words (design 2026-12-30, S7): the asking person tells the agent, or
writes into its instructions, when it shall work by itself; the agent sets it up.

- `list_automations` (level 1): her automatic tasks with this agent, and what a new one
  needs: the time now, her time zone, the spaces a rule may listen to with their channels.
- `create_automation` (level 2, its floor `confirm`): one ordinary automation of hers,
  through `AutomationService`, always after her release of exactly these words and terms.
  As in "Meine Aufgaben" her own rights decide (`standing.person`), not the lesser of
  hers and the agent's a run writes with: else no agent could be set up to listen to a
  channel, which takes who manages the space. A channel it names is one the run sees.
  It reports into her DM with the agent or into a channel.

Both only alone with her, and never in an automation's own run: no rule makes rules. The
AI chat has neither (`policy.NOT_ASSISTANT`), as it owns no automations. Changing and
ending one stays in "Meine Aufgaben"."""

import uuid
from datetime import datetime, time
from typing import Annotated, Any, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.access import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import AppError
from app.core.pagination import PageParams
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext
from app.modules.agents.toolbox.shown import shown
from app.modules.agents.toolbox.writing import effect, leaks_into, refusal, refused
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.automations.models import (
    DEFAULT_QUIET_SECONDS,
    MAX_INSTRUCTION_CHARS,
    EventType,
)
from app.modules.automations.schemas import (
    AutomationCreate,
    ChannelPlaceIn,
    DmPlaceIn,
    EventIn,
    HeartbeatIn,
    OnceIn,
    RecurringIn,
)
from app.modules.automations.service import AutomationService, AutomationView
from app.modules.automations.standing import person
from app.modules.automations.watchable import watchable_spaces
from app.modules.messaging.channels import ChannelService
from app.modules.messaging.models import Conversation
from app.modules.messaging.visibility import ConversationReader
from app.modules.tickets.models import TicketKind
from app.modules.users.repository import UserRepository
from app.runtime.loop import ToolResult

SOURCE = "automation"
CLOCK: Clock = SYSTEM_CLOCK
SPACES = 20
CHANNELS = 20
LISTED = 50
ONLY_ALONE = (
    "Not allowed here: automatic tasks are set up only in the direct messages with the "
    "person alone, when she asks for it, never by an automatic task itself."
)
LISTENS_WHERE_IT_REPORTS = (
    "Not possible: a rule that reports into a channel listens to that channel's space, for "
    "messages to that very channel alone. To listen elsewhere, leave report_to_channel_id "
    "out: it then reports into these direct messages. Nothing was set up; tell the person."
)
UNRELEASED = "The person has not released this call; nothing was set up."
ZONE_FALLBACK = "UTC"
CREATES = "create_automation"
IN_A_ZONE = ("recurring", "heartbeat")


class ListAutomationsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateAutomationArgs(BaseModel):
    """Flat, as models fill it in; `schedule` builds what the API takes."""

    model_config = ConfigDict(extra="forbid")

    instruction: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_INSTRUCTION_CHARS),
    ]
    kind: Literal["once", "recurring", "heartbeat", "event"]
    at: AwareDatetime | None = Field(None, description="once: ISO time with its offset")
    cron: str | None = Field(None, max_length=100, description="recurring: five fields")
    interval_minutes: int | None = Field(None, description="heartbeat: 15 to 1440")
    active_days: list[int] | None = Field(
        None, max_length=7, description="heartbeat: 1 (Monday) to 7; all days if left out"
    )
    active_from: time | None = Field(None, description="heartbeat: local; whole day if left out")
    active_until: time | None = None
    time_zone: str | None = Field(None, max_length=64, description="IANA name; hers if left out")
    event_type: EventType | None = Field(None, description="event: what to listen to")
    space_id: uuid.UUID | None = Field(
        None, description="event: the space to listen to (left out with report_to_channel_id)"
    )
    channel_id: uuid.UUID | None = Field(
        None, description="message.posted: one channel only (all of the space if left out)"
    )
    ticket_kind: TicketKind | None = Field(None, description="ticket.created: one kind only")
    quiet_seconds: int = Field(
        DEFAULT_QUIET_SECONDS, ge=60, le=86_400, description="event: collect this long first"
    )
    report_to_channel_id: uuid.UUID | None = Field(
        None, description="answers go to this channel (into these direct messages if left out)"
    )

    @model_validator(mode="after")
    def _complete(self) -> Self:
        needed = {
            "once": self.at,
            "recurring": self.cron,
            "heartbeat": self.interval_minutes,
            "event": self.event_type,
        }[self.kind]
        if needed is None:
            raise ValueError(f"{self.kind} needs its time or event")
        if self.kind == "event" and self.space_id is None and self.report_to_channel_id is None:
            raise ValueError("event needs space_id")
        return self

    def schedule(self, zone: str) -> OnceIn | RecurringIn | HeartbeatIn | EventIn:
        zone = self.time_zone or zone
        if self.kind == "once":
            assert self.at is not None
            return OnceIn(kind="once", at=self.at)
        if self.kind == "recurring":
            assert self.cron is not None
            return RecurringIn(kind="recurring", cron=self.cron, time_zone=zone)
        if self.kind == "heartbeat":
            assert self.interval_minutes is not None
            return HeartbeatIn(
                kind="heartbeat",
                interval_minutes=self.interval_minutes,
                active_days=self.active_days or list(range(1, 8)),
                active_from=self.active_from or time(0),
                active_until=self.active_until or time(0),
                time_zone=zone,
            )
        assert self.event_type is not None
        in_channel = self.report_to_channel_id is not None
        return EventIn(
            kind="event",
            event_type=self.event_type,
            quiet_seconds=self.quiet_seconds,
            filter_ticket_kind=self.ticket_kind,
            watch_space_id=None if in_channel else self.space_id,
            channel_id=None if in_channel else self.channel_id,
        )


async def _alone(ctx: ToolContext) -> bool:
    if ctx.run.own_automation or ctx.run.event_rule:
        return False
    return await ctx.alone_with() is not None


async def _zone(ctx: ToolContext) -> str:
    user = await UserRepository(ctx.session).get(ctx.run.org_id, ctx.run.user_id)
    return (user.time_zone if user is not None else None) or ZONE_FALLBACK


async def zone_of(ctx: ToolContext, args: dict[str, Any]) -> str | None:
    """The zone a task with these (checked) arguments would run in; None for a kind that
    has none (`once` names an instant, an event comes when it comes)."""
    if args.get("kind") not in IN_A_ZONE:
        return None
    return str(args.get("time_zone") or await _zone(ctx))


def _when(view: AutomationView) -> str:
    row = view.row.automation
    parts: dict[str, object] = {
        "cron": row.cron,
        "every_minutes": row.interval_minutes,
        "event": row.event_type,
        "space_id": row.watch_space_id,
        "channel_id": row.filter_conversation_id,
        "next": row.next_due_at.isoformat(timespec="minutes") if row.next_due_at else None,
    }
    return " ".join(f"{name}={value}" for name, value in parts.items() if value is not None)


async def list_automations(ctx: ToolContext, args: ListAutomationsArgs) -> ToolResult:
    if not await _alone(ctx):
        return refusal(SOURCE, ONLY_ALONE)
    mine = await AutomationService(ctx.session).mine(
        ctx.actor, PageParams(limit=LISTED), ctx.run.agent_id
    )
    now: datetime = CLOCK.now()
    lines = [
        f"Now: {now.isoformat(timespec='minutes')}. Her time zone: {await _zone(ctx)}.",
        "Her automatic tasks with you:",
    ]
    for view in mine.items:
        row = view.row.automation
        words = "" if view.redacted else shown(row.instruction)
        lines.append(f"- {row.kind} state={row.state} {_when(view)}: {words}")
    if not mine.items:
        lines.append("- none")
    if mine.next_cursor:
        lines.append("- (more: she sees them all under her automatic tasks)")
    lines.append("Spaces an event may be watched in, with their channels:")
    named: set[uuid.UUID] = set()
    spaces = await watchable_spaces(
        ctx.session, ctx.actor, ctx.run.agent_id, PageParams(limit=SPACES)
    )
    open_to_ai = ai_space_ids(ctx.run.org_id, ctx.location)
    readable = set(await ctx.session.scalars(open_to_ai))
    for space in (s for s in spaces.items if s.id in readable):
        lines.append(f"- space id={space.id} {shown(space.name)}")
        channels = await ChannelService(ctx.session).list(
            ctx.actor, space.id, PageParams(limit=CHANNELS)
        )
        lines += [
            f"  - channel id={c.conversation.id} {shown(c.conversation.name or '')}"
            for c in channels.items
        ]
        if channels.items:  # their names are what the space's readers alone know
            named.add(space.id)
        if channels.next_cursor:
            lines.append("  - (more channels, not shown)")
    if spaces.next_cursor:
        lines.append("- (more spaces, not shown)")
    ctx.reads.spaces |= named
    return ToolResult(SOURCE, "\n".join(lines), {"asker_only": "true"}, frozenset(named))


def _listens_elsewhere(args: CreateAutomationArgs, channel: Conversation) -> bool:
    """Whether the call names another place to listen to than a rule reporting into
    `channel` has: its space, for messages the channel alone."""
    if args.channel_id is not None:
        return args.channel_id != channel.id
    return args.space_id is not None and (
        args.space_id != channel.space_id or args.event_type == EventType.MESSAGE_POSTED
    )


async def _checked(
    ctx: ToolContext, args: CreateAutomationArgs
) -> tuple[Actor, AutomationCreate] | ToolResult:
    """The automation the call would make and its owner, checked by every rule of the
    service's."""
    if not await _alone(ctx):
        return refusal(SOURCE, ONLY_ALONE)
    owner = await person(ctx.session, ctx.run.org_id, ctx.run.user_id)
    if owner is None:
        return refusal(SOURCE, NOT_FOUND)
    place: DmPlaceIn | ChannelPlaceIn = DmPlaceIn(type="dm")
    if args.report_to_channel_id is not None:
        place = ChannelPlaceIn(type="channel", conversation_id=args.report_to_channel_id)
    try:
        if isinstance(place, ChannelPlaceIn):
            reader = ConversationReader(ctx.session)
            channel = await reader.readable(ctx.actor, place.conversation_id)
            if args.kind == "event" and _listens_elsewhere(args, channel):
                return refusal(SOURCE, LISTENS_WHERE_IT_REPORTS)
        body = AutomationCreate(
            agent_id=ctx.run.agent_id,
            place=place,
            instruction=args.instruction,
            schedule=args.schedule(await _zone(ctx)),
        )
        _, found, _ = await AutomationService(ctx.session).checked(owner, body)
    except AppError as error:
        return refused(SOURCE, error.code)
    # Whoever manages a channel's space reads the instruction: the audience rule.
    if found.space_id is not None and (why := await leaks_into(ctx, found.space_id)):
        return refusal(SOURCE, why)
    return owner, body


async def create_automation(ctx: ToolContext, args: CreateAutomationArgs) -> ToolResult:
    found = await _checked(ctx, args)
    if isinstance(found, ToolResult):
        return found
    owner, body = found
    if not ctx.released:  # the gate asks for every call that would be made
        return refusal(SOURCE, UNRELEASED)

    async def write() -> ToolResult:
        view = await AutomationService(ctx.session).create(owner, body)
        made = view.row.automation
        text = f"Automatic task id={made.id} set up: {made.kind} {_when(view)}".rstrip()
        return ToolResult(SOURCE, text + ". She finds it under her automatic tasks.")

    return await effect(ctx, SOURCE, {}, write)


async def automation_subjects(ctx: ToolContext, args: CreateAutomationArgs) -> list[Subject] | None:
    """No release is asked for a call that is refused anyway. The release is bound to the
    zone its card names: another one in her profile since makes it stale."""
    if isinstance(await _checked(ctx, args), ToolResult):
        return None
    zone = await zone_of(ctx, args.model_dump())
    if zone is None:
        return []
    return [Subject("time_zone", uuid.uuid5(uuid.NAMESPACE_OID, zone), 0, None)]
