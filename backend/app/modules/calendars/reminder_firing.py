"""Firing a due reminder (plan M10 decision 8): what the due loop
(`app/worker/calendar_due.py`) does with one reminder, in the caller's transaction, so
that its notification and its next due time commit together or not at all. Any number
of workers may fire at once: the reminder is locked while it fires (`claim_due`,
`SKIP LOCKED`), and a notification is written once per person, event and occurrence.

- `gone`: its person no longer sees the event row (left the space, was uninvited, is
  deactivated; the row was deleted, or its calendar archived): the reminder is deleted,
  nothing is delivered.
- `past`: the occurrence is over (it ended, and began more than GRACE ago): skipped, so
  an outage brings no flood of late reminders; its next occurrence is reckoned.
- `sent`: an `event_reminder` notification for the person (ids and the occurrence's
  start only, never the event's content; an all-day occurrence by its day, 00:00 UTC,
  as all-day days float: review M10 task 6, R6-4), announced live (`notification.created`, for
  her alone); its next occurrence is reckoned. One notification per occurrence: a
  further reminder of it (60 and 10 minutes before) renews it, unread and on top, and
  announces it again.

No network call, nothing read from outside the database. The caller counts what was
fired once its transaction committed.
"""

import uuid
from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.calendars.event_times import day_floating
from app.modules.calendars.reminder_repository import ReminderRepository, claim_due
from app.modules.calendars.reminder_schedule import advance, rows
from app.modules.messaging.notification_repository import NotificationRepository
from app.modules.messaging.notifications import announce_as

GRACE = timedelta(minutes=5)

type Outcome = Literal["sent", "past", "gone"]


@dataclass(frozen=True, slots=True)
class Fired:
    reminder_id: uuid.UUID
    outcome: Outcome


async def fire_next(
    session: AsyncSession,
    now: datetime,
    *,
    skip: Collection[uuid.UUID] = (),
    claimed: Callable[[uuid.UUID], None] | None = None,
) -> Fired | None:
    """Fire the most overdue reminder due at `now` that no other worker holds; None:
    none is due. The caller commits. `claimed` hears of the reminder taken."""
    reminder = await claim_due(session, now, skip)
    if reminder is None:
        return None
    if claimed is not None:
        claimed(reminder.id)
    repo = ReminderRepository(session, reminder.org_id)
    if not await repo.sees(reminder):
        await repo.delete(reminder)
        return Fired(reminder.id, "gone")
    row = (await rows(session, reminder.org_id, [reminder.event_id]))[reminder.event_id]
    starts = reminder.occurs_at
    assert starts is not None  # a due reminder has an occurrence
    ends = starts + (row.event.ends_at - row.event.starts_at)
    outcome: Outcome = "past" if now >= max(ends, starts + GRACE) else "sent"
    if outcome == "sent":
        notes = NotificationRepository(session, reminder.org_id)
        shown = day_floating(starts, row.zone) if row.event.all_day else starts
        added = await notes.add_reminder(reminder.user_id, reminder.event_id, shown)
        person = EventActor(reminder.org_id, Principal.user(reminder.user_id))
        await announce_as(session, person, row.event.space_id, added)
    reminder.reminded_for = starts
    advance(reminder, row, now)
    await session.flush()
    return Fired(reminder.id, outcome)
