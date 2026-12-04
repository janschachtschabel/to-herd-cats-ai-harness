"""The calendar's reading tools (plan M10 decision 20, task 18): `list_calendars`,
`list_events`, `read_event` (`find_free_time`: `calendar_free_time.py`).

What they see is decided in one place, `calendars/agent_sight.py`: the lists' rule
within the run's read scope and the AI policy (in the statement), a private event of
others busy only, and the asking person's own events (her personal calendars, events
she sees in full only as organiser or attendee) in full only where she is alone with
the agent, busy times anywhere else. They take a `CallContext`, so `/mcp` serves them
too (task 20, decision 21: `agent_sight.for_client`, nothing is hers there, private
events busy, none she only attends, no mirrored calendar).

- Every event a tool returns notes its space: one read by its space's rule as read
  (`Reads.spaces`: the leak rule, `writing.leaks_into`, the strictest policy and
  `allowed_actor`'s rights check see it), one of the asking person's own as hers
  (`Reads.own_spaces`: the strictest policy alone, review R18-1/R18-2; she may not
  read that space, and the mark says who may read the row). Her own events in full
  mark the run (`Reads.personal`, journaled `read.personal`), the whole result, not
  line by line.
- Titles, places and texts often come from outside (imports, subscriptions): every
  result is framed `<untrusted source="calendar">` by the loop, like any tool result.
- What a write takes is named where an event is shown in full (review M10c-A-2):
  `read_event` its `version` (and an override's series and occurrence), `list_events`
  an occurrence's recurrence id (`occurrence=`, the wall time in the series' zone) or
  an override's series. Busy lines gain nothing.
- Whatever a tool may not see answers like an unknown id ("not found"). Alone with
  her, `list_events`' first page says how many of her own events it left out for the
  run's scope (`LEFT_OUT`, a count only; review R18-5); like her own rows, the count
  marks the run (re-check RC18-2).
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, StringConstraints, model_validator

from app.core.errors import AppError
from app.core.pagination import PageParams
from app.modules.agents.toolbox.base import NOT_FOUND, CallContext
from app.modules.calendars import agent_sight, zones
from app.modules.calendars.agent_sight import AgentSight
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent, EventVisibility
from app.modules.calendars.freebusy_repository import FreeBusyRepository
from app.modules.calendars.sight import Sight
from app.runtime.loop import ToolResult

SOURCE = "calendar"
CALENDARS = 50
EVENTS = 50
ATTENDEES = 100
MAX_SPAN = timedelta(days=62)
OWN = (
    "Events marked (yours) are the person's own: for her alone. Anything you write "
    "anywhere else waits for her release of exactly that text."
)
LEFT_OUT = (
    "({count} more of the person's own events may fall in this range but lie in spaces "
    "you may not read here; she sees them in her calendar.)"
)
Zone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=64)]
Cursor = Annotated[str, StringConstraints(max_length=500)]


class ListCalendarsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cursor: Cursor | None = None


class ListEventsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: AwareDatetime
    end: AwareDatetime
    calendar_id: uuid.UUID | None = None
    time_zone: Zone | None = None
    cursor: Cursor | None = None

    @model_validator(mode="after")
    def _span(self) -> Self:
        if not timedelta(0) < self.end - self.start <= MAX_SPAN:
            raise ValueError("end after start, at most 62 days")
        return self


class ReadEventArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID


async def sight_of(ctx: CallContext) -> AgentSight:
    """What the call's calendar tools see (`agent_sight`; the writing tools too)."""
    if ctx.from_outside:  # a token at `/mcp` (decision 21)
        return await agent_sight.for_client(ctx.session, ctx.actor, ctx.location)
    alone_with = await ctx.alone_with()
    return await agent_sight.for_call(ctx.session, ctx.actor, ctx.location, alone_with=alone_with)


async def list_calendars(ctx: CallContext, args: ListCalendarsArgs) -> ToolResult:
    seen = await sight_of(ctx)
    try:
        listed = await seen.calendars(PageParams(limit=CALENDARS, cursor=args.cursor))
    except AppError:
        return ToolResult(SOURCE, "Invalid cursor.", failed=True)
    lines: list[str] = []
    spaces: set[uuid.UUID] = set()
    hers: set[uuid.UUID] = set()
    own = False
    for row in listed.items:
        calendar = row.calendar
        personal = calendar.space_id in seen.personal_spaces
        (hers if personal else spaces).add(calendar.space_id)
        line = f"- calendar id={calendar.id} space={row.space_name!r} zone={calendar.time_zone}"
        if personal:
            if not seen.alone:  # her own: busy times only, here
                lines.append(f"{line} (the person's own: busy times only here)")
                continue
            own = True
            line += " (yours)"
        name = calendar.name if calendar.name is not None else "(default calendar)"
        lines.append(f"{line} name={name!r}")
    if listed.next_cursor:
        lines.append(f"(more: call again with cursor={listed.next_cursor})")
    return _result(ctx, lines, (spaces, hers), own, {})


async def list_events(ctx: CallContext, args: ListEventsArgs) -> ToolResult:
    seen = await sight_of(ctx)
    zone = args.time_zone or await _own_zone(ctx)
    attrs = {"from": args.start.isoformat(), "to": args.end.isoformat()}
    if zone not in zones.names():
        return ToolResult(SOURCE, "Unknown time zone.", attrs, failed=True)
    try:
        page = await seen.window(
            args.start,
            args.end,
            calendar_id=args.calendar_id,
            params=PageParams(limit=EVENTS, cursor=args.cursor),
            viewer_zone=zone,
        )
    except AppError as error:  # a code only: never anything of an event
        return ToolResult(SOURCE, f"Refused: {error.code}", attrs, failed=True)
    lines = [f"(times in {zone})"]
    spaces: set[uuid.UUID] = set()
    hers: set[uuid.UUID] = set()
    own = False
    for item in page.items:
        shown = seen.shown[item.event_id]
        (hers if shown.personal else spaces).add(item.space_id)
        at = when(item.start, item.end, item.all_day, zone)
        if shown.sight is not Sight.FULL:
            lines.append(f"- busy {at} event id={item.event_id} (no details)")
            continue
        own |= shown.own
        mark = " (yours)" if shown.own else ""
        line = f"- {at} title={item.title!r} event id={item.event_id}{mark}"
        line += _which(item.recurrence_id, item.series_id)
        if item.location:
            line += f" location={item.location!r}"
        if item.status != "confirmed":
            line += f" status={item.status}"
        lines.append(line)
    if len(lines) == 1:
        lines.append("No events.")
    if seen.left_out and args.cursor is None:  # alone with her: a count, nothing more
        lines.append(LEFT_OUT.format(count=len(seen.left_out)))
        own = True  # the count is of hers too: it marks the run (re-check RC18-2)
    if page.next_cursor:
        lines.append(f"(more: call again with cursor={page.next_cursor})")
    return _result(ctx, lines, (spaces, hers), own, attrs)


async def read_event(ctx: CallContext, args: ReadEventArgs) -> ToolResult:
    seen = await sight_of(ctx)
    attrs = {"id": str(args.event_id)}
    found = await seen.event(args.event_id)
    if found is None:
        return ToolResult(SOURCE, NOT_FOUND, attrs)
    event, shown = found
    zone = event.tzid or "UTC"
    read = (set(), {event.space_id}) if shown.personal else ({event.space_id}, set())
    at = when(event.starts_at, event.ends_at, event.all_day, zone)
    at += "" if event.all_day else f" ({zone})"
    if shown.sight is not Sight.FULL:
        lines = [f"busy {at}", f"recurrence: {event.rrule or '-'}", "(no details)"]
        return _result(ctx, lines, read, False, attrs)
    lines = [
        f"title: {event.title}" + (" (yours)" if shown.own else ""),
        f"version: {event.version}",
        *_override_of(event),
        f"when: {at}" + (" (first occurrence)" if event.recurring else ""),
        f"recurrence: {event.rrule or '-'}",
        f"location: {event.location or '-'}",
        f"status: {event.status}",
        f"private: {'yes' if event.visibility == EventVisibility.PRIVATE else 'no'}",
        f"busy: {'yes' if event.busy else 'no'}",
        f"attendees: {await _attendees(ctx, event)}",
    ]
    text = "\n".join(lines) + "\n\n" + (event.description or "")
    return _result(ctx, [text], read, shown.own, attrs)


def _which(recurrence_id: str | None, series_id: uuid.UUID | None) -> str:
    """What `update_event` takes for this line (review M10c-A-2): an occurrence of a
    series its recurrence id (the wall time in the series' zone); an override, which
    its own id changes alone, the series it belongs to."""
    if recurrence_id is not None:
        return f" occurrence={recurrence_id}"
    return f" series id={series_id}" if series_id is not None else ""


def _override_of(event: CalendarEvent) -> list[str]:
    """An override's series and the occurrence it stands for (`update_event` changes
    the series from there with the series' id and that occurrence)."""
    if event.series_id is None or event.recurrence_id is None:
        return []
    return [f"override of series {event.series_id}, occurrence {event.recurrence_id.isoformat()}"]


def _result(
    ctx: CallContext,
    lines: list[str],
    read: tuple[set[uuid.UUID], set[uuid.UUID]],
    own: bool,
    attrs: dict[str, str],
) -> ToolResult:
    """The result, noting what was read: the spaces read by their rule, the spaces of
    her own rows (`Reads.own_spaces`: the policy counts them, the mark says who may
    read them), and the mark for her own."""
    spaces, hers = read
    ctx.reads.spaces |= spaces
    ctx.reads.own_spaces |= hers
    if own:
        ctx.reads.personal = True
        lines = [OWN, *lines]
    return ToolResult(SOURCE, "\n".join(lines) or NOT_FOUND, attrs, frozenset(spaces))


async def _attendees(ctx: CallContext, event: CalendarEvent) -> str:
    """Each attendee by name, kind, role and answer; an address never by itself (it
    may be all a stranger's line says): unnamed, or named with something that holds
    an `@` (a file's CN is often the address, re-check RC18-3), it is "external
    attendee <n>"."""
    rows = await AttendeeRepository(ctx.session, ctx.actor.org_id).page(event.id, None, ATTENDEES)
    shown, unnamed = [], 0
    for row in rows:
        kind = row.attendee.principal_type
        label = row.name.strip()
        if kind is None and (not label or "@" in label):
            unnamed += 1
            label = f"external attendee {unnamed}"
        what = "external" if kind is None else str(kind)
        shown.append(f"{label} ({what}, {row.attendee.role}, {row.attendee.response})")
    return ", ".join(shown) or "-"


async def _own_zone(ctx: CallContext) -> str:
    """The asking person's own zone (`app_user.time_zone`), else UTC."""
    me = ctx.actor.principal.id
    own = (await FreeBusyRepository(ctx.session, ctx.actor.org_id).zones_of([me])).get(me)
    return own if own is not None and own in zones.names() else "UTC"


def when(start: datetime, end: datetime, all_day: bool, zone: str) -> str:
    """An occurrence's time: an all-day one by its days (they float on UTC days), any
    other in `zone`."""
    if all_day:
        first, last = start.astimezone(UTC).date(), (end.astimezone(UTC) - timedelta(days=1))
        days = first.isoformat() if last.date() <= first else f"{first} to {last.date()}"
        return f"all day {days}"
    tz = zones.zone(zone) if zone in zones.names() else UTC
    begins, ends = start.astimezone(tz), end.astimezone(tz)
    shown_end = f"{ends:%H:%M}" if ends.date() == begins.date() else f"{ends:%Y-%m-%d %H:%M}"
    return f"{begins:%Y-%m-%d %H:%M}–{shown_end}"
