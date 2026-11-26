"""One imported event as rows (plan M10 task 7b, decision 10): its times checked, then
made anew or written over the series its UID names.

- `plan`: every row's times through `event_times.check` (every write path does),
  charged to the import's budget (`spend`); a series with more RDATEs or EXDATEs than
  a calendar keeps (`DATES_MAX`) is `ical.over_limit`, a refusal of the check is
  counted by its code (`REFUSED`). Nothing is written before the plan stands.
- `create`: the series, its overrides, the addresses and the importer's reminders;
  each row announced as made (`event_writes.announce`, so the hooks reckon reminders).
- `update`: the series takes the file's content and times, its overrides are matched
  by recurrence id (changed, made, or tombstones where the file has none; a new one
  runs the hooks `series.ON_OVERRIDE` like an override made in the app, so the
  series' attendees, answers and reminders go along, R7b-4), the file's
  addresses replace the stored ones (the system's people and agents stay), the
  importer's reminders become the file's alarms when the event carries any (without
  a VALARM her reminders of it stay as they are). `sequence` is the file's, but at least
  one above the stored one when the time changed. Announced once with the fields it
  changed and the overrides it wrote; the invitations follow as for any change
  (`invitation_effects.after_change`). A row whose times or content stayed is left.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import ValidationFailed
from app.modules.calendars import zones
from app.modules.calendars.event_models import (
    DATES_MAX,
    CalendarEvent,
    EventStatus,
    EventVisibility,
)
from app.modules.calendars.event_repository import EventRepository, UidTaken
from app.modules.calendars.event_times import Checked, Times, check, series_of
from app.modules.calendars.event_writes import (
    CREATED,
    MAX_SEQUENCE,
    PLACING_FIELDS,
    UPDATED,
    announce,
    changed_fields,
    snapshot,
    tombstone,
)
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.drafts import Content, EventDraft, OverrideDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.import_people import set_addresses, set_reminders
from app.modules.calendars.invitation_effects import TIME_COLUMNS, after_change
from app.modules.calendars.models import Calendar
from app.modules.calendars.recurrence import Series, SeriesInvalid
from app.modules.calendars.recurrence_cost import Spend
from app.modules.calendars.reminder_schedule import reschedule
from app.modules.calendars.series import ON_OVERRIDE, Edited
from app.modules.calendars.series_rebase import store_times

ROW_WORK = 40  # a row's own work, as `expansion.ROW_WORK`
EVENT_REFUSED = "ical.event_refused"  # a check refused it for a reason reading allows
# A refusal of `event_times.check` as the problem it is in a file.
REFUSED = {
    **problems.FROM_SERIES,
    "event.too_long": "ical.too_long",
    "event.series_overlaps": "ical.series_overlaps",
}


@dataclass(frozen=True, slots=True)
class Planned:
    series: Checked
    overrides: dict[datetime, Checked]  # by recurrence id


def times_of(series: Series) -> Times:
    """A draft's series as a client would send its times."""
    if series.all_day:
        first = series.start.date()
        return Times(
            all_day=True,
            first_day=first,
            last_day=(series.start + series.duration - timedelta(days=1)).date(),
            rrule=series.rrule,
            rdates=series.rdates,
            exdates=series.exdates,
        )
    zone = series.tzid or "UTC"
    starts_at = zones.localise(series.start, zone)
    return Times(
        starts_at=starts_at,
        ends_at=starts_at + series.duration,
        tzid=zone,
        rrule=series.rrule,
        rdates=series.rdates,
        exdates=series.exdates,
    )


def stored_times(rows: Mapping[datetime | None, CalendarEvent]) -> dict[datetime | None, Checked]:
    """The stored rows' times as checked, by recurrence id (None: the series). Read
    where the rows live (the event loop); `plan` may then run in a thread."""
    found: dict[datetime | None, Checked] = {}
    for key, row in rows.items():
        try:
            series = series_of(row)
        except SeriesInvalid:
            continue
        found[key] = Checked(
            starts_at=row.starts_at,
            ends_at=row.ends_at,
            tzid=row.tzid,
            rrule=row.rrule,
            rdates=tuple(row.rdates),
            exdates=tuple(row.exdates),
            recurs_until=row.recurs_until,
            series=series,
        )
    return found


def _checked(series: Series, zone: str, spend: Spend, stored: Checked | None) -> Checked:
    """`stored` if they are the file's times (they passed every check when written, so
    they are not checked again), else the file's times checked."""
    wanted = replace(
        series,
        rdates=tuple(sorted(set(series.rdates))),
        exdates=tuple(sorted(set(series.exdates))),
    )
    if stored is not None and stored.series == wanted:
        return stored
    return check(times_of(series), zone, spend=spend)


def plan(
    draft: EventDraft,
    zone: str,
    spend: Spend,
    stored: Mapping[datetime | None, Checked] | None = None,
) -> Planned:
    """`stored`: the times of the rows the file is written over (`stored_times`); a
    row whose times are the file's costs its row work alone (R7b-3). Pure: it touches
    no row and no session, so `importing` runs it in a worker thread."""
    series = draft.series
    if len(series.rdates) > DATES_MAX or len(series.exdates) > DATES_MAX:
        raise Skip(problems.OVER_LIMIT)
    rows = stored or {}
    spend(ROW_WORK * (1 + len(draft.overrides)))
    try:
        checked = _checked(series, zone, spend, rows.get(None))
        overrides = {
            o.recurrence_id: _checked(o.series, zone, spend, rows.get(o.recurrence_id))
            for o in draft.overrides
        }
    except ValidationFailed as refused:
        raise Skip(REFUSED.get(refused.code, EVENT_REFUSED)) from None
    return Planned(checked, overrides)


def _content(content: Content) -> dict[str, object]:
    return {
        "title": content.title,
        "description": content.description,
        "location": content.location,
        "status": EventStatus(content.status.value),
        "visibility": EventVisibility(content.visibility.value),
        "busy": content.busy,
    }


def _write(
    row: CalendarEvent, content: Content, times: Checked, *, fresh: bool = False
) -> list[str]:
    """The file's content and times onto `row` (`fresh`: a new row); the stored fields
    that changed. Its `sequence` is the file's, for a stored row at least one above
    the stored one when its time changed."""
    before = {**snapshot(row), "sequence": row.sequence}
    for name, value in _content(content).items():
        setattr(row, name, value)
    store_times(row, times)
    fields = changed_fields(before, row)
    if fresh:
        row.sequence = content.sequence
        return fields
    raised = row.sequence + 1 if not PLACING_FIELDS.isdisjoint(fields) else row.sequence
    row.sequence = min(max(content.sequence, raised), MAX_SEQUENCE)
    return fields + (["sequence"] if row.sequence != before["sequence"] else [])


def _override(master: CalendarEvent, draft: OverrideDraft) -> CalendarEvent:
    return CalendarEvent(
        org_id=master.org_id,
        calendar_id=master.calendar_id,
        space_id=master.space_id,
        uid=master.uid,
        series_id=master.id,
        recurrence_id=draft.recurrence_id,
        organizer_type=master.organizer_type,
        organizer_id=master.organizer_id,
        organizer_email=master.organizer_email,
        sequence=0,
        version=1,
    )


async def _add(session: AsyncSession, row: CalendarEvent) -> None:
    try:
        await EventRepository(session, row.org_id).add(row)
    except UidTaken:  # made meanwhile by another import or write
        raise Skip(problems.DUPLICATE_UID) from None


async def create(
    session: AsyncSession,
    actor: Actor,
    calendar: Calendar,
    draft: EventDraft,
    planned: Planned,
    notes: Counter[str],
) -> None:
    master = CalendarEvent(
        org_id=actor.org_id,
        calendar_id=calendar.id,
        space_id=calendar.space_id,
        uid=draft.uid,
        organizer_type=actor.principal.type,
        organizer_id=actor.principal.id,
        organizer_email=draft.organiser,
        sequence=0,
        version=1,
    )
    _write(master, draft.content, planned.series, fresh=True)
    await _add(session, master)
    rows = [(master, draft.content)]
    for override in draft.overrides:
        row = _override(master, override)
        _write(row, override.content, planned.overrides[override.recurrence_id], fresh=True)
        await _add(session, row)
        rows.append((row, override.content))
    for row, content in rows:
        await set_addresses(session, row, content.attendees, notes)
    if draft.alarms:
        await set_reminders(session, actor, [row for row, _ in rows], draft.alarms)
    for row, _ in rows:
        await announce(session, actor, row, CREATED)


async def update(
    session: AsyncSession,
    actor: Actor,
    master: CalendarEvent,
    overrides: Sequence[CalendarEvent],
    draft: EventDraft,
    planned: Planned,
    notes: Counter[str],
) -> list[str] | None:
    """Writes the file over the series; the fields it changed, None if it changed
    nothing at all."""
    was = EventStatus(master.status)
    fields = _write(master, draft.content, planned.series)
    if master.organizer_email != draft.organiser:
        master.organizer_email = draft.organiser
        fields.append("organizer_email")
    stored = {o.recurrence_id: o for o in overrides}
    wanted = {o.recurrence_id: o for o in draft.overrides}
    gone = [o for key, o in stored.items() if key not in wanted]
    for old in gone:
        tombstone(old)
    await session.flush()  # a tombstone blocks no recurrence id
    written: list[CalendarEvent] = list(gone)
    made: list[CalendarEvent] = []
    rows = [(master, draft.content)]
    for key, override in wanted.items():
        row = stored.get(key)
        if row is None:
            row = _override(master, override)
            _write(row, override.content, planned.overrides[key], fresh=True)
            await _add(session, row)
            for hook in ON_OVERRIDE:  # attendees and reminders, as for an app-made one
                await hook(session, master, row)
            made.append(row)
        elif _write(row, override.content, planned.overrides[key]):
            row.version += 1
            written.append(row)
        rows.append((row, override.content))
    people = False
    for row, content in rows:
        people |= await set_addresses(session, row, content.attendees, notes)
    reminded = bool(draft.alarms) and await set_reminders(
        session, actor, [row for row, _ in rows], draft.alarms
    )
    if not (fields or written or made or people or reminded):
        return None
    master.version += 1
    await session.flush()
    await announce(session, actor, master, UPDATED, fields, overrides=written)
    for row in made:
        await announce(session, actor, row, CREATED)
    moved = not TIME_COLUMNS.isdisjoint(fields)
    edited = Edited(master, fields, reached=tuple(written))
    await after_change(session, actor, master, edited, moved=moved, was=was)
    if reminded and PLACING_FIELDS.isdisjoint(fields):  # the announce reckoned none
        await reschedule(session, [row for row, _ in rows])
    return fields
