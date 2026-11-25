"""Review M10 task 6, locks and the round (real commits). R6-2: a write of an event and the firing of one of its reminders
take their locks in opposite orders. The write locks the event row (`FOR UPDATE`) and
then, announcing itself, its reminders (`reminder_schedule.reschedule`); the firing
locks the reminder (`claim_due`) and then inserts the notification, whose foreign key
needs the event row (`FOR KEY SHARE`, which a `FOR UPDATE` blocks). Met halfway they
wait for each other until PostgreSQL ends one of them as a deadlock: the person's
write (a 500) or the firing."""

import asyncio
from typing import Any

import pytest
from sqlalchemy import select, text

from app.modules.calendars import reminder_firing, reminder_schedule
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.reminder_firing import fire_next
from app.modules.calendars.reminder_schedule import reschedule
from app.worker.calendar_due import BATCH, CalendarDue
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.test_calendar_due_loop import DUE, _events, _reminders_sent

__all__ = ["RealDb"]


async def _waiting(real_db: RealDb) -> int:
    async with real_db.database.session_factory() as session:
        count = await session.scalar(
            text(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND wait_event_type = 'Lock'"
            )
        )
        return int(count or 0)


async def test_a_write_and_a_firing_of_its_reminder_do_not_deadlock(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    [event_id] = await _events(real_db, 1, monkeypatch)
    factory = real_db.database.session_factory

    async def fire() -> str:
        async with factory() as session, session.begin():
            fired = await fire_next(session, DUE)
            assert fired is not None
            return fired.outcome

    async with factory() as writer, writer.begin():
        event = await writer.scalar(select(CalendarEvent).where(CalendarEvent.id == event_id))
        assert event is not None
        locked = await EventRepository(writer, event.org_id).lock(event_id)  # as every write
        assert locked is not None
        firing = asyncio.create_task(fire())  # claims the reminder, then needs the event
        for _ in range(200):
            if await _waiting(real_db) == 1 or firing.done():
                break
            await asyncio.sleep(0.05)
        await reschedule(writer, [locked], now=DUE)  # the write announces itself
    assert await asyncio.wait_for(firing, timeout=10) == "sent"
    assert len(await _reminders_sent(real_db)) == 1


async def test_fifty_reminders_that_cannot_fire_hold_no_other(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R6-5: the round passes a failing reminder over only for its own rest; BATCH of
    them at the head use up every round (which then asks for the next at once)."""
    ids = await _events(real_db, BATCH + 1, monkeypatch)
    broken, healthy = set(ids[:BATCH]), ids[-1]
    plain = reminder_schedule.advance

    def advance(reminder: Any, row: Any, now: Any) -> None:
        if reminder.event_id in broken:
            raise RuntimeError("cannot be reckoned")
        plain(reminder, row, now)

    monkeypatch.setattr(reminder_firing, "advance", advance)
    loop = CalendarDue(real_db.database, clock=SettableClock(DUE), paused=lambda: False)
    for _ in range(3):
        await loop.round()
    assert [event_id for _, event_id, _ in await _reminders_sent(real_db)] == [healthy]
