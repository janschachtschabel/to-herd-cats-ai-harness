"""One occurrence imported without its series (review M10 task 7b, R7b-1): a detached
instance (`ical.drafts.InstanceDraft`), as an override exported alone or one
occurrence a person was sent.

- It names the live series with its UID in the calendar (none: `ical.override_orphaned`,
  nothing is made of it alone). The importer must see that series in full before
  anything else is judged (`ical.private_untouched`), so the answer tells nothing of
  what a series she does not see has (RC7b-2).
- Then one of its occurrences: its RECURRENCE-ID read in the series' form
  (`named_wall`: a date on the series' start time or midnight, a floating time as the
  series' wall time, an instant as the occurrence starting then, `recurrence_id_at`);
  one the series does not name, or deleted, is `ical.override_unmatched`. The series
  itself is never written.
- Then as an override written from a file (`importing`): full sight of the stored
  override (`ical.private_untouched`), the visibility rule
  (`ical.visibility_organiser_only`), its times checked (unchanged ones not again),
  the stored override written over or a new one made (the hooks `series.ON_OVERRIDE`
  run for it; moved from the occurrence it replaces, its people's answers reset and
  they are told, as for PATCH `scope=this`, RC7b-1), its addresses, its alarms when
  it carries any. Counted as `updated` when it wrote anything, else `unchanged`.
"""

import asyncio
from collections import Counter
from datetime import date, datetime, time

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.calendars import recurrence_ids, sight
from app.modules.calendars.event_models import CalendarEvent, EventStatus, EventVisibility
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_times import series_of
from app.modules.calendars.event_writes import (
    CREATED,
    PLACING_FIELDS,
    UPDATED,
    Scope,
    announce,
    audit_admin_write,
)
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.budget import Budget
from app.modules.calendars.ical.drafts import InstanceDraft, OverrideDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.import_checks import VISIBILITY_ORGANISER_ONLY, require_full_sight
from app.modules.calendars.import_people import set_addresses, set_reminders
from app.modules.calendars.import_plan import moved_from
from app.modules.calendars.import_rows import (
    EVENT_REFUSED,
    add_row,
    override_row,
    plan_one,
    stored_times,
    write_row,
)
from app.modules.calendars.invitation_effects import TIME_COLUMNS, after_change
from app.modules.calendars.models import Calendar
from app.modules.calendars.recurrence import Series, SeriesInvalid
from app.modules.calendars.recurrence_cost import Spend
from app.modules.calendars.reminder_schedule import reschedule
from app.modules.calendars.series import ON_OVERRIDE, Edited
from app.modules.calendars.transfer_repository import TransferRepository


def named_wall(series: Series, named: date | datetime, spend: Spend) -> datetime | None:
    """The recurrence id `named` gives in `series`, if the series has that occurrence
    and has not deleted it. Pure."""
    wall: datetime | None
    if isinstance(named, datetime) and named.tzinfo is not None:
        if series.all_day:
            wall = datetime.combine(named.date(), time())
        else:
            wall = recurrence_ids.ids_at(series, [named], spend).get(named)
    elif isinstance(named, datetime):
        wall = datetime.combine(named.date(), time()) if series.all_day else named
    else:
        wall = datetime.combine(named, time() if series.all_day else series.start.time())
    if wall is None or wall in series.exdates:
        return None
    return wall if wall in recurrence_ids.named(series, [wall], spend) else None


async def import_instance(
    session: AsyncSession,
    actor: Actor,
    calendar: Calendar,
    draft: InstanceDraft,
    budget: Budget,
    notes: Counter[str],
    peeked: list[CalendarEvent],
) -> str:
    master = await TransferRepository(session, actor.org_id).series_by_uid(calendar.id, draft.uid)
    if master is None:
        raise Skip(problems.OVERRIDE_ORPHANED)
    # sight first: nothing below may tell what a series she does not see has (RC7b-2)
    seen, by_power = await require_full_sight(session, actor, [master])
    peeked.extend(by_power)
    try:
        shape = series_of(master)
    except SeriesInvalid:
        raise Skip(EVENT_REFUSED) from None
    if shape.rule is None and not shape.rdates:
        raise Skip(problems.OVERRIDE_UNMATCHED)  # a single event has no occurrences
    wall = await asyncio.to_thread(named_wall, shape, draft.named, budget.spend)
    if wall is None:
        raise Skip(problems.OVERRIDE_UNMATCHED)
    stored = await EventRepository(session, actor.org_id).override_at(master.id, wall)
    if stored is not None:
        _, more = await require_full_sight(session, actor, [stored])
        peeked.extend(more)
        by_power = [*by_power, *more]
    if not (sight.organises(actor, master) or sight.admin_power(actor)):
        now = stored.visibility if stored else master.visibility
        if EventVisibility(draft.content.visibility.value) != now:
            raise Skip(VISIBILITY_ORGANISER_ONLY)
    known = stored_times({wall: stored}).get(wall) if stored else None
    checked = await asyncio.to_thread(
        plan_one, draft.series, calendar.time_zone, budget.spend, known, draft.utc_start
    )
    if stored is None:
        row = override_row(master, OverrideDraft(wall, draft.series, draft.content))
        write_row(row, draft.content, checked, fresh=True)
        await add_row(session, row)
        for hook in ON_OVERRIDE:  # attendees and reminders, as for an app-made one
            await hook(session, master, row)
        await set_addresses(session, row, draft.content.attendees, notes)
        if draft.alarms:
            await set_reminders(session, actor, [row], draft.alarms)
        await announce(session, actor, row, CREATED)
        fields = ["recurrence_id"]
        made = [(row, moved_from(shape, wall, row))]  # as PATCH scope=this (RC7b-1)
        await after_change(
            session,
            actor,
            master,
            Edited(master, []),
            moved=False,
            was=EventStatus(master.status),
            made=made,
        )
    else:
        row, was = stored, EventStatus(stored.status)
        fields = write_row(row, draft.content, checked)
        people = await set_addresses(session, row, draft.content.attendees, notes)
        reminded = bool(draft.alarms) and await set_reminders(session, actor, [row], draft.alarms)
        if not (fields or people or reminded):
            return "unchanged"
        row.version += 1
        await session.flush()
        await announce(session, actor, row, UPDATED, fields)
        moved = not TIME_COLUMNS.isdisjoint(fields)
        await after_change(session, actor, row, Edited(row, fields), moved=moved, was=was)
        if reminded and PLACING_FIELDS.isdisjoint(fields):  # the announce reckoned none
            await reschedule(session, [row])
    await audit_admin_write(
        session,
        actor,
        seen,
        change="import",
        scope=Scope.THIS,
        fields=fields,
        overrides_by_power=any(r is not master for r in by_power),
    )
    return "updated"
