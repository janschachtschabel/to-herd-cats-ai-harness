"""The free-slot search (plan M10 task 5, decisions 4 and 9): where every person asked
is free, within working hours, a page at a time.

Asks like free/busy (`directory.read`, 50 people, 62 days, the same count of 60
queries in 10 minutes; a refused query does not count), then lays slots of
`duration` through the busy times (`slots.free_slots`, pure). The hours are wall
times of `zone`: the one asked for, else the asker's own (`app_user.time_zone`),
else UTC. An unknown zone is 422 `calendar.invalid_time_zone`, hours that end before
they begin 422 `calendar.invalid_working_hours`, a slot longer than the range or not a
multiple of 5 minutes 422 `calendar.invalid_duration` (slots lie on the 5-minute grid,
so a page is the slots of one long page from its cursor on). A page holds at most
`limit` slots; its cursor is the end of its last slot, and the next page lays slots
from there. A person whose calendar is too dense to compute
(`freebusy.Availability.not_computable`) is not considered: the slots are laid for the
others and the page names her in `not_considered` (every page alike), never refused
for her alone. `except_event` (and `except_occurrence`) leave the event being
changed out, as free/busy does.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import ValidationFailed
from app.core.pagination import decode_parts_cursor, encode_parts_cursor, invalid_cursor
from app.modules.calendars import freebusy, zones
from app.modules.calendars.busy_spans import DEFAULT_ZONE
from app.modules.calendars.freebusy_repository import FreeBusyRepository
from app.modules.calendars.intervals import STEP, Interval
from app.modules.calendars.slots import DEFAULT_HOURS, WorkingHours, free_slots


@dataclass(frozen=True, slots=True)
class SlotQuery:
    people: Sequence[uuid.UUID]
    start: datetime
    end: datetime
    duration: timedelta
    zone: str | None = None
    hours: WorkingHours = DEFAULT_HOURS
    limit: int = 10
    cursor: str | None = None
    except_event: uuid.UUID | None = None
    except_occurrence: datetime | None = None


@dataclass(frozen=True, slots=True)
class SlotPage:
    """`busy` and `zone`: each person's busy times the slots were laid through, and
    the zone of the working hours (an agent's `find_free_time` names both)."""

    slots: list[Interval]
    cursor: str | None
    not_considered: list[uuid.UUID]
    busy: dict[uuid.UUID, list[Interval]]
    zone: str


async def find_slots(
    session: AsyncSession, actor: Actor, query: SlotQuery, *, run: bool = False
) -> SlotPage:
    """See the module's docstring. `run`: as `freebusy.count` (a run's step counts
    inside its transaction, under the runs' own key)."""
    await require(session, actor, Action.DIRECTORY_READ)
    asked = freebusy.checked(query.people, query.start, query.end)
    if query.hours.end <= query.hours.start:
        raise ValidationFailed(code="calendar.invalid_working_hours")
    if query.duration % STEP or query.duration > query.end - query.start:
        raise ValidationFailed(code="calendar.invalid_duration")
    if query.zone is not None and query.zone not in zones.names():
        raise ValidationFailed(code="calendar.invalid_time_zone")
    after = _after(query.cursor)
    await freebusy.count(session, actor, run=run)
    zone = query.zone or await _own_zone(session, actor)
    start = max(query.start, after) if after is not None else query.start
    # Every page reads the whole range, so a page is what one long page holds from its
    # cursor on, and who is not considered does not change from page to page.
    known = await freebusy.busy_of(
        session,
        actor,
        asked,
        query.start,
        query.end,
        except_event=query.except_event,
        except_occurrence=query.except_occurrence,
    )
    if start >= query.end:
        return SlotPage([], None, known.not_computable, known.busy, zone)
    found = free_slots(
        known.busy,
        start=start,
        end=query.end,
        duration=query.duration,
        hours=query.hours,
        zone=zone,
        limit=query.limit + 1,
    )
    page = found[: query.limit]
    more = len(found) > query.limit
    cursor = encode_parts_cursor(page[-1].end.isoformat()) if more else None
    return SlotPage(page, cursor, known.not_computable, known.busy, zone)


async def _own_zone(session: AsyncSession, actor: Actor) -> str:
    own = (await FreeBusyRepository(session, actor.org_id).zones_of([actor.principal.id])).get(
        actor.principal.id
    )
    return own if own is not None and own in zones.names() else DEFAULT_ZONE


def _after(cursor: str | None) -> datetime | None:
    if not cursor:
        return None
    (text,) = decode_parts_cursor(cursor, 1)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError as exc:
        raise invalid_cursor(exc) from exc
    if moment.tzinfo is None:
        raise invalid_cursor()
    return moment
