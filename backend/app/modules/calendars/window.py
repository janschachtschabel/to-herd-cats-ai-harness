"""The event window (plan M10 decision 6): every occurrence overlapping `[start, end)`
of the events the caller may list, by (start, event id), a page at a time.

- Which events: without `space_id` the lists' rule (`sight.listed_events_sql`: member
  spaces and what one attends; never by admin power, C1); with `space_id` the named
  way, through `access.require(calendar.read)` (an admin's look into a foreign team or
  personal space is audited), the events of that space alone. `mine` ("my events"):
  only those the caller attends, organises or is invited to (per row: who is invited
  to one override finds that occurrence). `query`: a title search among
  the events the caller sees in full, so hidden content answers nothing. The private
  events a page shows by admin power alone are audited (`calendar.private_read`).
- One statement loads every event that can reach the window (`recurs_until`), without
  its description; `expansion.effective` expands them (overrides take the place of
  their occurrence; all-day events by the viewer's days in `viewer_zone`, default UTC,
  so a viewer in UTC+13 or UTC−11 sees the day's event and not the neighbours').
- Its bounds lie in the years 1900 to 2399 as sent (422
  `calendar.window_out_of_range`), `from` before `to` (`calendar.invalid_window`).
- Paged by (start, event id); a cursor holds the viewer zone and is valid with it
  only (422 `calendar.cursor_time_zone`). A later page loads and expands from its
  cursor's start, not the whole window again (plan M10 Task 3c): an occurrence that
  starts there (all-day ones: their floating day, in any viewer zone) overlaps
  `[cursor start, end)`, and every one that does overlaps the window.
- At most 2,000 occurrences per call, and the expansion's counted work bounded
  (`expansion.Budget`: rows and rule candidates, so a calendar full of series that do
  not occur in the window stays readable); beyond, 422 `calendar.window_too_dense`,
  counted. The bound is per call, not per window: a later page expands from its
  cursor only, so a window over the bound answers 422 on its first page, but a page
  from a later cursor (any instant and id is one) may answer 200. That shows nothing
  new and keeps every call bounded; a 200 on a later page does not mean the window
  fits (review M10 task 3c, R3c-5).
- An agent's calendar tools (`agent_sight.py`, plan M10 task 18) pass `among`, the
  spaces AI may read (`ai/policy_filters.ai_space_ids`, in the statement), and
  `judge`, their own decision on how much of each row they see (in place of
  `sight.of`; only on the lists' rule, never the named way or a title search); over
  `/mcp` also `kinds`, the kinds of calendar served (task 20: never a mirrored one).
"""

import uuid
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.errors import ValidationFailed
from app.core.pagination import PageParams, decode_tagged_cursor, encode_tagged_cursor
from app.modules.audit.recorder import record_private_event_reads
from app.modules.calendars import expansion, recurrence, sight, zones
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_schemas import OccurrenceOut
from app.modules.calendars.metrics import WINDOW_TOO_DENSE
from app.modules.calendars.recurrence import Occurrence
from app.modules.calendars.recurrence_series import bounded
from app.modules.calendars.sight import Kinds, Sight, SpaceIds

MAX_OCCURRENCES = expansion.MAX_OCCURRENCES  # 2,000
VIEWER_ZONE = "UTC"
FIRST_WALL = datetime(recurrence.FIRST_YEAR, 1, 1)
LAST_WALL = datetime(recurrence.LAST_YEAR + 1, 1, 1)

type Found = tuple[Occurrence, CalendarEvent, Sight]
# How much of a row the caller sees, from the row and whether it reads its space and
# attends it (by default `sight.of` on the lists' rule or the named way).
type Judge = Callable[[CalendarEvent, bool, bool], Sight]


def too_dense() -> ValidationFailed:
    WINDOW_TOO_DENSE.inc()
    return ValidationFailed("Too many occurrences in the window", code="calendar.window_too_dense")


async def list_window(
    session: AsyncSession,
    actor: Actor,
    *,
    start: datetime,
    end: datetime,
    calendar_ids: list[uuid.UUID] | None,
    space_id: uuid.UUID | None,
    mine: bool,
    query: str | None,
    params: PageParams,
    viewer_zone: str | None = None,
    budget: expansion.Budget | None = None,
    among: SpaceIds | None = None,
    judge: Judge | None = None,
    kinds: Kinds | None = None,
) -> pagination.Page[OccurrenceOut]:
    """See the module's docstring. `budget`: a caller that measures hands its own in
    and reads what the call spent (rows, candidates); a new one otherwise. `among`:
    only events of these spaces; `judge`: in place of `sight.of` (lists only);
    `kinds`: only events of calendars of these kinds."""
    if judge is not None and (space_id is not None or query is not None):
        # the named way counts admin power, a title search filters by `sight.full_sql`
        raise ValueError("a judge decides on the lists' rule only, without a title search")
    if not (_in_years(start) and _in_years(end)):
        raise ValidationFailed(code="calendar.window_out_of_range")
    if end <= start:
        raise ValidationFailed(code="calendar.invalid_window")
    zone = viewer_zone or VIEWER_ZONE
    try:
        zones.zone(zone)
    except zones.ZoneUnknown:
        raise ValidationFailed(code="calendar.invalid_time_zone") from None
    after = _after(params.cursor, zone)
    start, end = bounded(start), bounded(end)
    if after is not None:
        # Pages run by (start, id): a later page needs only what starts at or after
        # its cursor, and whatever starts there overlaps the window from there too.
        start = max(start, bounded(after[0]))
    named = space_id is not None
    if space_id is not None:
        await require(session, actor, Action.CALENDAR_READ, space_id)
    rule, reads = sight.window_sql(actor, space_id=space_id, mine=mine, among=among, kinds=kinds)
    repo = EventRepository(session, actor.org_id)
    budget = budget if budget is not None else expansion.Budget()
    rows = await repo.in_window(
        rule,
        reads,
        start,
        end,
        calendar_ids=calendar_ids,
        title=query,
        full=sight.full_sql(actor, named=named),
        attends=sight.attends_sql(actor),
        limit=budget.rows_allowed() + 1,
    )
    seen: dict[uuid.UUID, Sight] = {}
    facts = {event.id: (reading, attending) for event, reading, attending in rows}
    for event, reading, attending in rows:
        found_sight = (
            judge(event, reading, attending)
            if judge is not None
            else sight.of(actor, event, reads=reading, attends=attending, named=named)
        )
        if found_sight is not Sight.NONE:
            seen[event.id] = found_sight
    shown = [event for event, _, _ in rows if event.id in seen]
    try:
        budget.charge(len(rows) - len(shown))
        taken = await repo.overridden([event.id for event in shown if event.recurring])
        expanded = expansion.effective(shown, taken, start, end, viewer_zone=zone, budget=budget)
    except expansion.TooDense:
        raise too_dense() from None
    found: list[Found] = [(occurrence, event, seen[event.id]) for occurrence, event in expanded]
    found.sort(key=lambda f: (f[0].start, f[1].id))
    if after is not None:
        found = [f for f in found if (f[0].start, f[1].id) > after]
    page = found[: params.limit]
    more = len(found) > params.limit
    shown_by_power = [
        (event.id, event.space_id, event.calendar_id)
        for _, event, event_sight in page
        if event_sight is Sight.FULL
        and sight.by_admin_power(
            actor,
            event,
            reads=facts[event.id][0],
            attends=facts[event.id][1],
            named=named,
        )
    ]
    if shown_by_power:
        await record_private_event_reads(session, actor, shown_by_power)
    return pagination.Page[OccurrenceOut](
        items=[OccurrenceOut.of(event, occurrence, seen) for occurrence, event, seen in page],
        next_cursor=encode_tagged_cursor(page[-1][0].start, page[-1][1].id, zone) if more else None,
    )


def _after(cursor: str | None, zone: str) -> tuple[datetime, uuid.UUID] | None:
    """Where the page starts: a cursor is valid only with the viewer zone it was made
    with, whose days decided which all-day events the earlier pages held."""
    if not cursor:
        return None
    start, event_id, made_in = decode_tagged_cursor(cursor)
    if made_in != zone:
        raise ValidationFailed(code="calendar.cursor_time_zone")
    return start, event_id


def _in_years(bound: datetime) -> bool:
    """Whether the aware `bound`, read in the offset it came with, lies in the years
    events may (1900 to 2399; the end of 2399 included as a window's end)."""
    return FIRST_WALL <= bound.replace(tzinfo=None) <= LAST_WALL
