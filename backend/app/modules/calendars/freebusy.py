"""Free/busy (plan M10 task 5, decision 4): availability is no content.

`busy(session, actor, people, start, end)` → per person, her busy times in
`[start, end)`, merged, sorted and rounded outward to 5 minutes (`intervals.rounded`),
never an id, a title, a calendar or a space. The window is widened to the 5-minute grid
before anything is loaded and the rounded answer cut back to it, so any window answers
the day's answer cut to it (a narrow one does not tell an event's minute).

- Whose events: those in her personal space's calendars, those she organises, and
  those she is invited to and did not decline (unanswered and tentative answers
  count); a team event makes only its attendees and organiser busy. Only `busy`
  events, never cancelled ones; tentative events count; a private event counts like
  any other (its times only). Overrides count at their own time and with their own
  attendees, deleted occurrences not at all (`expansion.effective`, its budget: beyond
  it 422 `calendar.window_too_dense`, counted).
- All-day events are busy from the start to the end of their days in the person's own
  time zone (`app_user.time_zone`, decision 9; UTC without one).
- Agents are always free (an empty list); an id that is no active person and no agent
  the directory shows the asker is left out of the answer.
- Who asks: whoever holds `directory.read` (everyone but guests; 403), for at most 50
  people (`calendar.too_many_people`, none: `calendar.no_people`) and 62 days
  (`calendar.window_too_long`) in the years 1900 to 2399; at most 60 queries in 10
  minutes per asker (`LIMIT`, PostgreSQL's rate limiter, judged at the wall time,
  `LIMIT_CLOCK`; 429 `calendar.freebusy_limited` with `Retry-After`, counted). The
  free-slot search (`slot_search.py`) asks through the same checks and count.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.clock import Clock
from app.core.errors import RateLimited, ValidationFailed
from app.core.principal import PrincipalType
from app.core.ratelimit import LONG, RateLimiter
from app.modules.calendars import expansion, zones
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_times import floating_day
from app.modules.calendars.freebusy_repository import FreeBusyRepository
from app.modules.calendars.intervals import (
    Interval,
    ceil_step,
    clipped,
    floor_step,
    merged,
    rounded,
)
from app.modules.calendars.metrics import FREEBUSY_LIMITED
from app.modules.calendars.recurrence import Occurrence
from app.modules.calendars.window import FIRST_WALL, LAST_WALL, too_dense
from app.modules.totp.timing import WallClock

MAX_PEOPLE = 50
MAX_SPAN = timedelta(days=62)
LIMIT = 60
LIMIT_WINDOW = timedelta(minutes=10)
LIMITED = "calendar.freebusy_limited"
DEFAULT_ZONE = "UTC"
# The time the query limit counts by: the wall time, like every rate limit (tests set
# a `SettableClock`).
LIMIT_CLOCK: Clock = WallClock()


async def busy(
    session: AsyncSession,
    actor: Actor,
    people: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
) -> dict[uuid.UUID, list[Interval]]:
    """See the module's docstring."""
    asked = await admit(session, actor, people, start, end)
    return await busy_of(session, actor, asked, start, end)


async def admit(
    session: AsyncSession,
    actor: Actor,
    people: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
) -> list[uuid.UUID]:
    """The right, the bounds and the query limit, in that order (a refused query does
    not count); the ids asked for, each once, in order."""
    await require(session, actor, Action.DIRECTORY_READ)
    asked = checked(people, start, end)
    await count(session, actor)
    return asked


def checked(people: Sequence[uuid.UUID], start: datetime, end: datetime) -> list[uuid.UUID]:
    """The bounds of a query; the ids asked for, each once, in order."""
    asked = list(dict.fromkeys(people))
    if not asked:
        raise ValidationFailed(code="calendar.no_people")
    if len(asked) > MAX_PEOPLE:
        raise ValidationFailed(code="calendar.too_many_people")
    if not (_in_years(start) and _in_years(end)):
        raise ValidationFailed(code="calendar.window_out_of_range")
    if end <= start:
        raise ValidationFailed(code="calendar.invalid_window")
    if end - start > MAX_SPAN:
        raise ValidationFailed(code="calendar.window_too_long")
    return asked


async def count(session: AsyncSession, actor: Actor) -> None:
    """One query of the asker, else 429; commits (a refused query is what is
    counted)."""
    limiter = RateLimiter(session, limit=LIMIT, window=LIMIT_WINDOW)
    key = f"{LONG}freebusy:{actor.principal}"
    now = LIMIT_CLOCK.now()
    if await limiter.acquire(key, now) is not None:
        return
    FREEBUSY_LIMITED.inc()
    refused = RateLimited(code=LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused


async def busy_of(
    session: AsyncSession,
    actor: Actor,
    asked: Sequence[uuid.UUID],
    start: datetime,
    end: datetime,
) -> dict[uuid.UUID, list[Interval]]:
    """The busy times of the people and agents among `asked` the asker may find, after
    `admit`."""
    repo = FreeBusyRepository(session, actor.org_id)
    persons = await repo.zones_of(asked)
    rest = [i for i in asked if i not in persons]
    agents = set()
    if rest and await can(session, actor, Action.AI_USE):
        agents = await repo.agents(rest, viewer=actor.principal.id)
    # Rows are loaded and expanded for the window widened to the grid, then rounded and
    # merged, and only then cut to it: the answer for any window is the day's answer cut
    # to it, so a narrow window tells no more than the rounded one (review R5-1).
    spans = await _spans(session, repo, persons, floor_step(start), ceil_step(end))
    return {
        i: clipped(merged(rounded(s) for s in spans.get(i, ())), start, end)
        for i in asked
        if i in persons or i in agents
    }


async def _spans(
    session: AsyncSession,
    repo: FreeBusyRepository,
    persons: dict[uuid.UUID, str | None],
    start: datetime,
    end: datetime,
) -> dict[uuid.UUID, list[Interval]]:
    """Each person's busy spans as the events give them, unrounded."""
    if not persons:
        return {}
    spaces = await repo.personal_spaces(persons)
    budget = expansion.Budget()
    rows = await repo.busy_rows(persons, spaces, start, end, limit=budget.rows_allowed() + 1)
    whose = {event.id: _whose(event, invited, persons, spaces) for event, invited in rows}
    events = [event for event, _ in rows]
    found: dict[uuid.UUID, list[Interval]] = {person: [] for person in persons}
    try:
        taken = await EventRepository(session, repo.org_id).overridden(
            [event.id for event in events if event.recurring]
        )
        for zone, members in _by_zone(persons).items():
            mine = [event for event in events if whose[event.id] & members]
            for occurrence, event in expansion.effective(
                mine, taken, start, end, viewer_zone=zone, budget=budget
            ):
                span = _span(occurrence, event, zone)
                for person in whose[event.id] & members:
                    found[person].append(span)
    except expansion.TooDense:
        raise too_dense() from None
    return found


def _whose(
    event: CalendarEvent,
    invited: list[uuid.UUID],
    persons: dict[uuid.UUID, str | None],
    spaces: dict[uuid.UUID, uuid.UUID],
) -> set[uuid.UUID]:
    """Which of `persons` the event row makes busy."""
    found = set(invited)
    if (owner := spaces.get(event.space_id)) is not None:
        found.add(owner)
    if event.organizer_type == PrincipalType.USER and event.organizer_id in persons:
        found.add(event.organizer_id)
    return found


def _by_zone(persons: dict[uuid.UUID, str | None]) -> dict[str, set[uuid.UUID]]:
    """The people by the zone their all-day days are read in (a zone `tzdata` no longer
    knows counts as none)."""
    groups: dict[str, set[uuid.UUID]] = {}
    for person, zone in persons.items():
        known = zone if zone is not None and zone in zones.names() else DEFAULT_ZONE
        groups.setdefault(known, set()).add(person)
    return groups


def _span(occurrence: Occurrence, event: CalendarEvent, zone: str) -> Interval:
    if not event.all_day:
        return Interval(occurrence.start, occurrence.end)
    return Interval(floating_day(occurrence.start, zone), floating_day(occurrence.end, zone))


def _in_years(bound: datetime) -> bool:
    return FIRST_WALL <= bound.replace(tzinfo=None) <= LAST_WALL
