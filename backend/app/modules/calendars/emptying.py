"""Emptying a calendar at once, set-based (review R13c-5; M10c-C-2/C-3): a linked
calendar let go without its events or read anew (`sync/releasing.py`) and every
archived calendar (`archiving.archive_calendar`: an archived calendar never comes back,
so nothing of it is kept).

The people holding a notification about one of its rows are found in one query, the
copies of its rows are kept for their accounts and their event links locked
(`withdrawal.before_deleting`, re-check RC16-2), every row of the calendar (series,
overrides, tombstones) goes in one statement with what hangs on it by the foreign keys
(attendees, reminders, notifications, event links), one `calendar.emptied` outbox event
announces it when a row went (ids only; one `calendar.changed` live, `live.py`) and
each person noted is told her activity changed. Its cost does not grow with the number
of events. Nobody is told a cancellation: the event leaves her lists, her activity and
her mirror copy (as unlinking with „entfernen“ does, rulings M10b B-6/C-5).

The worker's upkeep runs it too, on the rows a writer that raced an archive left in an
archived calendar, a bounded batch at a time (`archived_rows.py`, re-check
RC-M10c-C-1)."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.outbox import emit
from app.modules.calendars.live import EMPTIED
from app.modules.calendars.reminder_schedule import tell
from app.modules.calendars.sync.release_repository import ReleaseRepository, rows_of
from app.modules.calendars.sync.withdrawal import before_deleting


async def empty_calendar(
    session: AsyncSession,
    actor: Actor,
    space_id: uuid.UUID,
    calendar_id: uuid.UUID,
    *,
    among: Sequence[uuid.UUID] | None = None,
) -> None:
    """Every row of the calendar outright (or those of `among`); the caller orders the
    locks (event links and events before the calendar, as `releasing.release`, unless
    the calendar's own writer takes the calendar first, as a subscription's fetch
    does)."""
    repo = ReleaseRepository(session, actor.org_id)
    rows = rows_of(calendar_id, among)
    noted = await repo.noted_people(rows)
    await before_deleting(session, actor, rows)
    if await repo.delete_events(rows):
        await emit(
            session,
            type=EMPTIED,
            actor=actor,
            space_id=space_id,
            subject_type="calendar",
            subject_id=calendar_id,
            payload={"calendar_id": str(calendar_id)},
        )
    for user_id in noted:
        await tell(session, actor.org_id, user_id)
