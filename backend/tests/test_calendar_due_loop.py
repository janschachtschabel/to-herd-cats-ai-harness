"""Reminders in the due loop under real commits (plan M10 task 6, decision 8): three
loops on one database, each with connections of its own, remind exactly once; a crash
before the commit leaves the reminder due; nothing fires in maintenance; the worker's
due loop takes reminders as one of its parts and counts what it fired."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.db import Database
from app.core.metrics import REGISTRY
from app.modules.calendars import reminder_schedule
from app.modules.calendars.event_times import Times
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.reminder_firing import fire_next
from app.modules.calendars.service import CalendarService, NewCalendar
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User
from app.worker.calendar_due import BATCH, CalendarDue
from app.worker.due import DueLoop
from tests.factories_calendar import actor_of
from tests.real_db import RealDb
from tests.support.clock import SettableClock

T0 = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
START = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
DUE = START - timedelta(minutes=10)  # the organiser's default reminder
LOOPS = 3


def _counted(outcome: str) -> float:
    found = REGISTRY.get_sample_value("herd_calendar_reminders_total", {"outcome": outcome})
    return found or 0.0


async def _events(real_db: RealDb, count: int, monkeypatch: pytest.MonkeyPatch) -> list[uuid.UUID]:
    """`count` events of the owner at START, each with her default reminder, committed."""
    monkeypatch.setattr(reminder_schedule, "CLOCK", SettableClock(T0))
    async with real_db.database.session_factory() as session:
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        actor = await actor_of(session, owner)
        space = await session.scalar(
            select(Space).where(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == owner.id)
        )
        assert space is not None
        calendar = await CalendarService(session).create(actor, space.id, NewCalendar("Mein"))
        times = Times(all_day=False, starts_at=START, ends_at=START + timedelta(hours=1))
        made = [
            await EventService(session).create(actor, calendar.id, NewEvent(f"T{i}", times))
            for i in range(count)
        ]
        await session.commit()
        return [event.id for event in made]


async def _reminders_sent(real_db: RealDb) -> list[tuple[uuid.UUID, uuid.UUID, datetime]]:
    async with real_db.database.session_factory() as session:
        rows = await session.execute(
            select(Notification.user_id, Notification.calendar_event_id, Notification.occurs_at)
            .where(Notification.reason == NotificationReason.EVENT_REMINDER)
            .order_by(Notification.calendar_event_id)
        )
        return [(row[0], row[1], row[2]) for row in rows]


@pytest.fixture
async def databases(real_db: RealDb) -> AsyncIterator[list[Database]]:
    """One `Database` (engine, pool) per loop, as separate workers have."""
    made = [Database(get_settings().test_database_url) for _ in range(LOOPS)]
    yield made
    for database in made:
        await database.dispose()


def _running() -> bool:
    return False


async def test_three_loops_remind_exactly_once(
    real_db: RealDb, databases: list[Database], monkeypatch: pytest.MonkeyPatch
) -> None:
    ids = await _events(real_db, 200, monkeypatch)
    sent = _counted("sent")
    clock = SettableClock(DUE)
    loops = [CalendarDue(database, clock=clock, paused=_running) for database in databases]
    for _ in range(20):
        more = await asyncio.gather(*(loop.round() for loop in loops))
        if not any(more):
            break
    assert not any(await asyncio.gather(*(loop.round() for loop in loops)))
    found = await _reminders_sent(real_db)
    assert sorted(event_id for _, event_id, _ in found) == sorted(ids)
    assert {occurs_at for _, _, occurs_at in found} == {START}
    assert _counted("sent") == sent + 200
    assert BATCH < 200  # the rounds took more than one batch


async def test_a_crash_before_the_commit_leaves_the_reminder_due(
    real_db: RealDb, databases: list[Database], monkeypatch: pytest.MonkeyPatch
) -> None:
    [event_id] = await _events(real_db, 1, monkeypatch)
    crashing, surviving = databases[0], databases[1]
    async with crashing.session_factory() as session:
        await session.begin()
        fired = await fire_next(session, DUE)
        assert fired is not None and fired.outcome == "sent"
        await session.rollback()  # the worker dies before its commit
    assert await _reminders_sent(real_db) == []
    loop = CalendarDue(surviving, clock=SettableClock(DUE + timedelta(seconds=20)), paused=_running)
    assert await loop.round() is False
    [(_, reminded, occurs_at)] = await _reminders_sent(real_db)
    assert (reminded, occurs_at) == (event_id, START)
    await loop.round()
    assert len(await _reminders_sent(real_db)) == 1


async def test_a_reminder_another_worker_holds_is_passed_over(
    real_db: RealDb, databases: list[Database], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _events(real_db, 1, monkeypatch)
    holding, other = databases[0], databases[1]
    loop = CalendarDue(other, clock=SettableClock(DUE), paused=_running)
    async with holding.session_factory() as session, session.begin():
        assert await fire_next(session, DUE) is not None  # holds the row, not committed
        assert await asyncio.wait_for(loop.fire_one(), timeout=5) is None
    assert await loop.fire_one() is None  # committed: the next one is not due
    assert len(await _reminders_sent(real_db)) == 1


async def test_nothing_fires_in_maintenance(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _events(real_db, 1, monkeypatch)
    clock = SettableClock(DUE)
    assert await CalendarDue(real_db.database, clock=clock, paused=lambda: True).round() is False
    assert await DueLoop(real_db.database, clock=clock, paused=lambda: True).round() is False
    assert await _reminders_sent(real_db) == []


async def test_the_due_loop_reminds_and_counts(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _events(real_db, 1, monkeypatch)
    past = _counted("past")
    clock = SettableClock(START + timedelta(hours=2))  # an outage: the event is over
    await DueLoop(real_db.database, clock=clock, paused=_running).round()
    assert _counted("past") == past + 1
    assert await _reminders_sent(real_db) == []
    async with real_db.database.session_factory() as session:
        due = await session.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.occurs_at.is_not(None))
        )
    assert due == 0
