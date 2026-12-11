"""A firing never waits for its event (review M10 task 6, R6-2, R6-5), under real
commits: while someone holds the event row against key locks (a deletion), the firing
leaves its reminder for a later round and the round goes on; a reminder whose firing
raises is set aside, a backoff later each time it fails in a row, counted, and a
firing that succeeds ends the streak."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select, text

from app.core.metrics import REGISTRY
from app.modules.calendars import reminder_firing, reminder_schedule
from app.modules.calendars.reminder_firing import SET_ASIDE_FIRST, SET_ASIDE_MAX, fire_next
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.worker.calendar_due import BATCH, CalendarDue
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.test_calendar_due_loop import DUE, START, _events, _reminders_sent

__all__ = ["RealDb"]


def _set_aside() -> float:
    found = REGISTRY.get_sample_value("herd_calendar_reminders_total", {"outcome": "set_aside"})
    return found or 0.0


async def _reminder(real_db: RealDb, event_id: uuid.UUID) -> CalendarEventReminder:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(CalendarEventReminder).where(CalendarEventReminder.event_id == event_id)
        )
        assert found is not None
        return found


async def test_a_firing_leaves_a_reminder_whose_event_is_held_for_a_later_round(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    [held_id, free_id] = await _events(real_db, 2, monkeypatch)
    factory = real_db.database.session_factory
    loop = CalendarDue(real_db.database, clock=SettableClock(DUE), paused=lambda: False)
    async with factory() as holder, holder.begin():
        await holder.execute(  # as a deletion of the row does
            text("SELECT id FROM calendar_event WHERE id = :id FOR UPDATE"), {"id": held_id}
        )
        async with factory() as session, session.begin():
            claimed = await session.scalar(
                select(CalendarEventReminder.id).where(CalendarEventReminder.event_id == held_id)
            )
            fired = await fire_next(session, DUE, skip=[])
            if fired is not None and fired.reminder_id != claimed:  # the free one came first
                fired = await fire_next(session, DUE, skip=[fired.reminder_id])
            assert fired is not None and (fired.reminder_id, fired.outcome) == (claimed, "held")
        assert await loop.round() is False  # the free one fires, the held one waits
        assert [e for _, e, _ in await _reminders_sent(real_db)] == [free_id]
    assert (await _reminder(real_db, held_id)).next_at == DUE  # still due
    assert await loop.round() is False
    assert sorted(e for _, e, _ in await _reminders_sent(real_db)) == sorted([held_id, free_id])


async def test_a_reminder_that_cannot_fire_is_set_aside_a_backoff_later(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    [event_id] = await _events(real_db, 1, monkeypatch)
    plain, broken = reminder_schedule.advance, [True]

    def advance(reminder: Any, row: Any, now: Any, *args: Any) -> None:
        if broken[0]:
            raise RuntimeError("cannot be reckoned")
        plain(reminder, row, now, *args)

    monkeypatch.setattr(reminder_firing, "advance", advance)
    clock = SettableClock(DUE)
    loop = CalendarDue(real_db.database, clock=clock, paused=lambda: False)
    counted = _set_aside()
    assert await loop.round() is False
    first = await _reminder(real_db, event_id)
    assert (first.next_at, first.fire_errors) == (DUE + SET_ASIDE_FIRST, 1)
    clock.set(DUE + SET_ASIDE_FIRST)
    assert await loop.round() is False
    second = await _reminder(real_db, event_id)
    assert (second.next_at, second.fire_errors) == (clock.now() + 2 * SET_ASIDE_FIRST, 2)
    assert _set_aside() == counted + 2
    broken[0] = False
    clock.set(second.next_at)
    assert await loop.round() is False
    fired = await _reminder(real_db, event_id)
    assert (fired.fire_errors, fired.reminded_for) == (0, START)
    assert len(await _reminders_sent(real_db)) == 1
    assert SET_ASIDE_FIRST * 2**16 > SET_ASIDE_MAX >= timedelta(minutes=1)


async def test_a_round_of_held_reminders_asks_for_no_next_round_at_once(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A round that fired nothing (every reminder it claimed was held or set aside)
    does not ask the due loop for the next round at once, so it does not spin while a
    deletion holds the events."""
    await _events(real_db, BATCH + 1, monkeypatch)
    loop = CalendarDue(real_db.database, clock=SettableClock(DUE), paused=lambda: False)
    async with real_db.database.session_factory() as holder, holder.begin():
        await holder.execute(text("SELECT id FROM calendar_event FOR UPDATE"))
        assert await loop.round() is False
    assert await _reminders_sent(real_db) == []
    assert await loop.round() is True  # BATCH fired, one is left
    assert await loop.round() is False
    assert len(await _reminders_sent(real_db)) == BATCH + 1
