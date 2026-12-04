"""One imported event as rows (plan M10 task 7b, decision 10): its times checked, then
made anew or written over the series its UID names.

- The times are checked first (`import_plan`, re-exported here); nothing is written
  before the plan stands.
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
  (`invitation_effects.after_change`), a new override's as for PATCH `scope=this`:
  moved from the occurrence it replaces, its people's answers reset and they are
  told (RC7b-1). A row whose times or content stayed is left.
"""

from collections import Counter
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars.event_models import (
    CalendarEvent,
    EventStatus,
    EventVisibility,
)
from app.modules.calendars.event_repository import EventRepository, UidTaken
from app.modules.calendars.event_times import Checked, series_of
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
from app.modules.calendars.import_plan import (
    EVENT_REFUSED,
    REFUSED,
    ROW_WORK,
    Planned,
    moved_from,
    plan,
    plan_one,
    stored_times,
    times_of,
)
from app.modules.calendars.invitation_effects import TIME_COLUMNS, after_change
from app.modules.calendars.models import Calendar
from app.modules.calendars.recurrence import Series, SeriesInvalid
from app.modules.calendars.reminder_schedule import reschedule
from app.modules.calendars.series import ON_OVERRIDE, Edited
from app.modules.calendars.series_rebase import store_times

__all__ = [
    "EVENT_REFUSED",
    "REFUSED",
    "ROW_WORK",
    "Planned",
    "add_row",
    "create",
    "override_row",
    "plan",
    "plan_one",
    "stored_times",
    "times_of",
    "update",
    "write_row",
]


def _content(content: Content) -> dict[str, object]:
    return {
        "title": content.title,
        "description": content.description,
        "location": content.location,
        "status": EventStatus(content.status.value),
        "visibility": EventVisibility(content.visibility.value),
        "busy": content.busy,
    }


def write_row(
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


def override_row(master: CalendarEvent, draft: OverrideDraft) -> CalendarEvent:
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
        # the AI mark and the hold of its series, like every new override (M10c-A-1/A-4)
        created_by_run_id=master.created_by_run_id,
        copy_out=master.copy_out,
        sequence=0,
        version=1,
    )


async def add_row(session: AsyncSession, row: CalendarEvent) -> None:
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
    write_row(master, draft.content, planned.series, fresh=True)
    await add_row(session, master)
    rows = [(master, draft.content)]
    for override in draft.overrides:
        row = override_row(master, override)
        write_row(row, override.content, planned.overrides[override.recurrence_id], fresh=True)
        await add_row(session, row)
        rows.append((row, override.content))
    for row, content in rows:
        await set_addresses(session, row, content.attendees, notes)
    if draft.alarms:
        await set_reminders(session, actor, [row for row, _ in rows], draft.alarms)
    for row, _ in rows:
        await announce(session, actor, row, CREATED)


def _readable(row: CalendarEvent) -> Series | None:
    try:
        return series_of(row)
    except SeriesInvalid:
        return None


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
    answered = _readable(master)  # the series as its people answered it
    fields = write_row(master, draft.content, planned.series)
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
    replaced: list[tuple[CalendarEvent, bool]] = []  # made, and moved from its occurrence
    rows = [(master, draft.content)]
    for key, override in wanted.items():
        row = stored.get(key)
        if row is None:
            row = override_row(master, override)
            write_row(row, override.content, planned.overrides[key], fresh=True)
            await add_row(session, row)
            for hook in ON_OVERRIDE:  # attendees and reminders, as for an app-made one
                await hook(session, master, row)
            made.append(row)
            replaced.append((row, moved_from(answered, key, row)))
        elif write_row(row, override.content, planned.overrides[key]):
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
    await after_change(session, actor, master, edited, moved=moved, was=was, made=replaced)
    if reminded and PLACING_FIELDS.isdisjoint(fields):  # the announce reckoned none
        await reschedule(session, [row for row, _ in rows])
    return fields
