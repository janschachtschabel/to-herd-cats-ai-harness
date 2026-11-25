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

- `held`: another transaction holds the event row or the person against key locks (a
  deletion): nothing changes, the reminder stays due for a later round. The firing
  takes both `FOR KEY SHARE SKIP LOCKED` right after its claim, so it never waits for
  anything while it holds the reminder, and event writes (which lock the event row,
  then its reminders) lock `FOR NO KEY UPDATE`, which does not hold it: a write and a
  firing never wait for each other in a circle (review M10 task 6, R6-2).

A reminder whose firing raised is set aside (`set_aside`, in a transaction of its
own, as automations' terms are): due again SET_ASIDE_FIRST later, doubling with every
failure in a row (`fire_errors`) up to SET_ASIDE_MAX; a firing that succeeds ends the
streak. So a reminder that cannot fire holds no other, and the loop never spins on it
(R6-5).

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
from app.modules.calendars.reminder_repository import (
    ReminderRepository,
    claim_due,
    claim_failed,
)
from app.modules.calendars.reminder_schedule import advance, rows
from app.modules.messaging.notification_repository import NotificationRepository
from app.modules.messaging.notifications import announce_as

GRACE = timedelta(minutes=5)
SET_ASIDE_FIRST = timedelta(minutes=1)
SET_ASIDE_MAX = timedelta(hours=1)

# `set_aside` is the due loop's: a firing that raised (`set_aside`).
type Outcome = Literal["sent", "past", "gone", "held", "set_aside"]


@dataclass(frozen=True, slots=True)
class Fired:
    reminder_id: uuid.UUID
    outcome: Outcome


async def fire_next(
    session: AsyncSession,
    now: datetime,
    *,
    skip: Collection[uuid.UUID] = (),
    claimed: Callable[[uuid.UUID, datetime], None] | None = None,
) -> Fired | None:
    """Fire the most overdue reminder due at `now` that no other worker holds; None:
    none is due. The caller commits. `claimed` hears of the reminder taken and when it
    was due."""
    reminder = await claim_due(session, now, skip)
    if reminder is None:
        return None
    if claimed is not None:
        assert reminder.next_at is not None  # a due reminder
        claimed(reminder.id, reminder.next_at)
    repo = ReminderRepository(session, reminder.org_id)
    if not await repo.hold_keys(reminder):
        return Fired(reminder.id, "held")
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
        if added is not None:
            person = EventActor(reminder.org_id, Principal.user(reminder.user_id))
            await announce_as(session, person, row.event.space_id, added)
    reminder.reminded_for = starts
    reminder.fire_errors = 0
    advance(reminder, row, now)
    await session.flush()
    return Fired(reminder.id, outcome)


async def set_aside(
    session: AsyncSession, reminder_id: uuid.UUID, due_at: datetime, now: datetime
) -> bool:
    """Its firing at `due_at` failed: due again a backoff later (the caller commits).
    False: it is no longer due then (a write reckoned it), or another worker holds it."""
    reminder = await claim_failed(session, reminder_id, due_at)
    if reminder is None:
        return False
    reminder.fire_errors += 1
    doublings = min(reminder.fire_errors - 1, 16)  # past the bound anyway
    reminder.next_at = now + min(SET_ASIDE_FIRST * 2**doublings, SET_ASIDE_MAX)
    await session.flush()
    return True
