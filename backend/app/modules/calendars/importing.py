"""Importing an iCalendar file into a calendar (plan M10 task 7b, decision 10).

- Who: `calendar.moderate` in the calendar's space (`importable`; a calendar the caller
  may not see answers 404 `calendar.not_found`, an admin outside the space passes
  `access.require`, audited once: by the route's check before it reads the body). The
  import checks it again in its own transaction, without a second audit.
- Reading: `ical_bounded.parse_bounded` (a child process under a CPU-time limit, after
  the counted budget of `reading.parse`), at most `MAX_EVENTS` events in the
  calendar's zone; the route reads and scans the file and parses it before this
  transaction begins (no pooled connection waits on it).
- Writing (`import_ics`): one transaction, each event in a savepoint of its own (a
  refused event leaves nothing behind and the others stand; one the database refuses
  by a constraint is `ical.event_rejected`, any other database error fails the
  import, R7b-7). Matched by UID: a live
  series with the file's UID is written over (`import_rows.update`) unless the
  importer does not see it and every override in full (`ical.private_untouched`,
  never overwritten), or the file changes the visibility of one she neither organises
  nor administers, an occurrence it overrides anew included
  (`ical.visibility_organiser_only`); any other UID, a tombstone's
  too, makes a new event (`import_rows.create`) organised by the importer, with the
  file's organiser kept as `organizer_email`. Matching reads a private event (an
  unchanged answer says the file holds its content): seen in full by admin power
  alone it is `calendar.private_read`, written in the import's transaction after the
  event's savepoint (kept when the event is refused); a write over it is
  `calendar.admin_write` too (change `import`).
- Work: every event's times are checked as on every write path, except a row whose
  stored times are the file's (they passed the checks when written: only its row work
  is charged, R7b-3), and what the checks scan is charged to one budget per import
  (`IMPORT_WORK`, counted as `recurrence_cost` prices it, never the clock); once it
  is spent, the event being written and every later one are `ical.over_budget`.
  The checks of each event run in a worker thread (`asyncio.to_thread`: `plan` is
  pure), so the event loop serves other requests meanwhile; between events the
  import awaits its savepoints. One import's write phase runs at a time per process
  (`import_gate.writing`, R7b-3).
- The result counts what was made, written over and left as it was, and everything
  left out by code (the reader's codes and `IMPORT_CODES`). One `calendar.imported`
  audit entry holds the counts. Services never commit: the caller owns the
  transaction.
"""

import asyncio
import uuid
from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require, visible_space_ids
from app.core.errors import Forbidden, NotFound
from app.modules.audit.recorder import record, record_private_event_reads
from app.modules.calendars import ical_bounded, sight
from app.modules.calendars.event_models import CalendarEvent, EventVisibility
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import Scope, audit_admin_write
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.budget import Budget
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.import_rows import (
    EVENT_REFUSED,
    REFUSED,
    create,
    plan,
    stored_times,
    update,
)
from app.modules.calendars.models import Calendar
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.service import calendar_not_found
from app.modules.calendars.sight import Seen, Sight
from app.modules.calendars.transfer_repository import TransferRepository

__all__ = ["ical_bounded"]

MAX_EVENTS = 5000
# Counted work of one import's checks (about a microsecond each: 5,000 single events
# cost 200,000, an endless weekly or yearly series under 200 (`recurrence_gaps.gap_floor`),
# one with more occurrences per period about 6,000, a rule matching once in years up to
# 300,000; a row the file leaves as stored costs its row work alone).
IMPORT_WORK = 10_000_000

PRIVATE_UNTOUCHED = "ical.private_untouched"
VISIBILITY_ORGANISER_ONLY = "ical.visibility_organiser_only"
# What an import leaves out besides what reading counts (`problems.CODES`).
IMPORT_CODES = frozenset(
    {PRIVATE_UNTOUCHED, VISIBILITY_ORGANISER_ONLY, EVENT_REFUSED, *REFUSED.values()}
)


@dataclass(slots=True)
class ImportResult:
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    skipped: Counter[str] = field(default_factory=Counter)


async def importable(
    session: AsyncSession, actor: Actor, calendar_id: uuid.UUID, *, audit: bool = True
) -> Calendar:
    """The calendar, if the actor may import into it; an admin's access to the space
    is audited by the route's check alone (`audit=False` for the import's own)."""
    calendar = await CalendarRepository(session, actor.org_id).find(
        calendar_id, visible_space_ids(actor)
    )
    if calendar is None:
        raise calendar_not_found()
    if not audit:
        if not await can(session, actor, Action.CALENDAR_MODERATE, calendar.space_id):
            raise Forbidden(code="auth.permission_denied")
        return calendar
    try:
        await require(session, actor, Action.CALENDAR_MODERATE, calendar.space_id)
    except NotFound:
        raise calendar_not_found() from None
    return calendar


async def import_ics(
    session: AsyncSession, actor: Actor, calendar_id: uuid.UUID, parsed: Parsed
) -> ImportResult:
    """Writes the parsed file into the calendar (see the module's contract)."""
    calendar = await importable(session, actor, calendar_id, audit=False)
    result = ImportResult(skipped=Counter(parsed.problems))
    budget = Budget(IMPORT_WORK)
    for draft in parsed.events:
        if budget.exhausted:
            result.skipped[problems.OVER_BUDGET] += 1
            continue
        notes: Counter[str] = Counter()
        peeked: list[CalendarEvent] = []
        try:
            async with session.begin_nested():
                outcome = await _one(session, actor, calendar, draft, budget, notes, peeked)
        except Skip as skip:
            result.skipped[skip.code] += 1
            continue
        except IntegrityError:  # its savepoint is rolled back; other errors fail it all
            result.skipped[problems.EVENT_REJECTED] += 1
            continue
        finally:
            if peeked:  # outside the savepoint: the read happened, refused or not
                ids = [(e.id, e.space_id, e.calendar_id) for e in peeked]
                await record_private_event_reads(session, actor, ids)
        result.skipped.update(notes)
        if outcome == "created":
            result.created += 1
        elif outcome == "updated":
            result.updated += 1
        else:
            result.unchanged += 1
    result.skipped = +result.skipped
    await record(
        session,
        actor,
        "calendar.imported",
        "calendar",
        calendar.id,
        {
            "space_id": str(calendar.space_id),
            "created": result.created,
            "updated": result.updated,
            "unchanged": result.unchanged,
            "skipped": sum(result.skipped.values()),
        },
    )
    return result


async def _one(
    session: AsyncSession,
    actor: Actor,
    calendar: Calendar,
    draft: EventDraft,
    budget: Budget,
    notes: Counter[str],
    peeked: list[CalendarEvent],
) -> str:
    master = await TransferRepository(session, actor.org_id).series_by_uid(calendar.id, draft.uid)
    if master is None:
        planned = await asyncio.to_thread(plan, draft, calendar.time_zone, budget.spend)
        await create(session, actor, calendar, draft, planned, notes)
        return "created"
    overrides = await EventRepository(session, actor.org_id).overrides_of(master.id)
    seen, by_power = await _require_full_sight(session, actor, [master, *overrides])
    peeked.extend(by_power)
    _require_visibility(actor, master, overrides, draft)
    stored = stored_times({None: master, **{o.recurrence_id: o for o in overrides}})
    planned = await asyncio.to_thread(plan, draft, calendar.time_zone, budget.spend, stored)
    fields = await update(session, actor, master, overrides, draft, planned, notes)
    if fields is None:
        return "unchanged"
    await audit_admin_write(
        session,
        actor,
        seen,
        change="import",
        scope=Scope.ALL,
        fields=fields,
        overrides_by_power=any(row is not master for row in by_power),
    )
    return "updated"


async def _require_full_sight(
    session: AsyncSession, actor: Actor, rows: list[CalendarEvent]
) -> tuple[Seen, list[CalendarEvent]]:
    """The series as the importer sees it, if she sees it and every override in full
    (the import reads the space: it passed `calendar.moderate` there), and the rows
    she sees in full by admin power alone."""
    attended = await EventRepository(session, actor.org_id).attended(rows, sight.attends_sql(actor))
    by_power = []
    for row in rows:
        attends = row.id in attended
        shown = sight.of(actor, row, reads=True, attends=attends, named=True)
        if shown is not Sight.FULL:
            raise Skip(PRIVATE_UNTOUCHED)
        if sight.by_admin_power(actor, row, reads=True, attends=attends, named=True):
            by_power.append(row)
    master = rows[0]
    return Seen(master, Sight.FULL, attends=master.id in attended), by_power


def _require_visibility(
    actor: Actor, master: CalendarEvent, overrides: list[CalendarEvent], draft: EventDraft
) -> None:
    """Only its organiser or an admin changes an event's visibility (task 3b): the
    series', a stored override's, or that of an occurrence the file overrides anew
    (its visibility would be the series', R7b-5)."""
    if sight.organises(actor, master) or sight.admin_power(actor):
        return
    if EventVisibility(draft.content.visibility.value) != master.visibility:
        raise Skip(VISIBILITY_ORGANISER_ONLY)
    stored = {o.recurrence_id: o.visibility for o in overrides}
    for override in draft.overrides:
        now = stored.get(override.recurrence_id, master.visibility)
        if EventVisibility(override.content.visibility.value) != now:
            raise Skip(VISIBILITY_ORGANISER_ONLY)
