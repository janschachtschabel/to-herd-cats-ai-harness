"""Each person's busy spans as her events give them, unrounded (plan M10 task 5,
decisions 4 and 6; `freebusy.py` rounds, merges and cuts them).

- Whose: an event row makes busy the owner of the personal space it lies in (in a
  calendar of her own or a linked one, never a subscription: review M10a-A-1), its
  organiser and the people invited to it who did not decline (per row, so an
  override's own attendees count).
- Expanded through `expansion.effective`, each row once (an all-day row once per zone
  its people read their days in: `app_user.time_zone`, UTC without one or when
  `tzdata` no longer knows it), under one `Budget` for the whole query.
- The budget's work (`expansion.MAX_WORK`) bounds the query: beyond it the query is
  422 `calendar.window_too_dense` (counted). Its occurrence cap
  (`expansion.MAX_OCCURRENCES`) bounds each person alone (review R5-2, R5-3): a person
  whose own rows give more occurrences in the window is `dense`, gets no spans, and
  nobody else's spans change.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.calendars import expansion, zones
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_times import floating_day
from app.modules.calendars.freebusy_except import Excepted
from app.modules.calendars.freebusy_repository import BusyRow, FreeBusyRepository
from app.modules.calendars.intervals import Interval
from app.modules.calendars.recurrence import Occurrence
from app.modules.calendars.window import too_dense

DEFAULT_ZONE = "UTC"


@dataclass(slots=True)
class Spans:
    """Per computable person her spans; `dense`, those over the occurrence cap."""

    found: dict[uuid.UUID, list[Interval]] = field(default_factory=dict)
    dense: set[uuid.UUID] = field(default_factory=set)


async def spans_of(
    session: AsyncSession,
    repo: FreeBusyRepository,
    persons: dict[uuid.UUID, str | None],
    start: datetime,
    end: datetime,
    *,
    left_out: Excepted = Excepted(),
) -> Spans:
    """See the module's docstring; `persons` maps each person to her own zone; what
    `left_out` names (the event being changed: rows, and occurrences of a series as
    if an override took them) makes nobody busy."""
    if not persons:
        return Spans()
    spaces = await repo.personal_spaces(persons)
    budget = expansion.Budget(occurrences=expansion.MAX_OCCURRENCES)
    rows = await repo.busy_rows(
        persons, spaces, start, end, limit=budget.rows_allowed() + 1, left_out=left_out.rows
    )
    taken = await EventRepository(session, repo.org_id).overridden(
        [row.event.id for row in rows if row.event.recurring]
    )
    taken |= left_out.occurrences
    zone_of = {person: _known(zone) for person, zone in persons.items()}
    spans = Spans(found={person: [] for person in persons})
    counts = dict.fromkeys(persons, 0)
    for row in rows:
        event = row.event
        concerned = _whose(row, persons, spaces)
        for zone, members in _groups(event, concerned, zone_of):
            members -= spans.dense
            if not members:
                continue
            try:
                found = expansion.effective(
                    [event], taken, start, end, viewer_zone=zone, budget=budget
                )
            except expansion.TooDense:
                if budget.spent() > budget.work:
                    raise too_dense() from None
                spans.dense |= members  # one row alone gives more than a person may
                continue
            for person in members:
                counts[person] += len(found)
                if counts[person] > budget.occurrences:
                    spans.dense.add(person)
                else:
                    spans.found[person] += (_span(o, event, zone) for o, _ in found)
    for person in spans.dense:
        del spans.found[person]
    return spans


def _whose(
    row: BusyRow, persons: dict[uuid.UUID, str | None], spaces: dict[uuid.UUID, uuid.UUID]
) -> set[uuid.UUID]:
    """Which of `persons` the event row makes busy."""
    event = row.event
    found = set(row.invited)
    if row.owners_busy and (owner := spaces.get(event.space_id)) is not None:
        found.add(owner)
    if event.organizer_type == PrincipalType.USER and event.organizer_id in persons:
        found.add(event.organizer_id)
    return found


def _groups(
    event: CalendarEvent, concerned: set[uuid.UUID], zone_of: dict[uuid.UUID, str]
) -> list[tuple[str, set[uuid.UUID]]]:
    """The zones to expand the row in, each with the people who read it there: a timed
    row once (its instants are the same in every zone), an all-day row per zone."""
    if not event.all_day:
        return [(DEFAULT_ZONE, set(concerned))]
    groups: dict[str, set[uuid.UUID]] = {}
    for person in concerned:
        groups.setdefault(zone_of[person], set()).add(person)
    return list(groups.items())


def _known(zone: str | None) -> str:
    """The zone a person's all-day days are read in (one `tzdata` dropped counts as
    none)."""
    return zone if zone is not None and zone in zones.names() else DEFAULT_ZONE


def _span(occurrence: Occurrence, event: CalendarEvent, zone: str) -> Interval:
    if not event.all_day:
        return Interval(occurrence.start, occurrence.end)
    return Interval(floating_day(occurrence.start, zone), floating_day(occurrence.end, zone))
