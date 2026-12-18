"""Retention of reminder notifications (module review M10a, A-6): the due loop removes
`event_reminder` notifications 30 days after the occurrence they remind of, in bounded
batches; every other notification stays. Real commits (the due loop's own sessions)."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core.retention import RETENTION, Upkeep, upkeep_after
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.users.models import User
from app.worker import due_cleanup
from app.worker.due import REMINDER_NOTICE_RETENTION, DueLoop
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.test_calendar_due_loop import START, _events

NOW = START + timedelta(days=40)


def test_the_period_is_the_catalogues() -> None:
    assert isinstance(RETENTION["notification"], Upkeep)
    assert upkeep_after("notification") == REMINDER_NOTICE_RETENTION == timedelta(days=30)


async def test_old_reminder_notices_go_in_batches(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    [event_id] = await _events(real_db, 1, monkeypatch)
    old = NOW - REMINDER_NOTICE_RETENTION - timedelta(minutes=1)
    young = NOW - REMINDER_NOTICE_RETENTION + timedelta(minutes=1)
    async with real_db.database.session_factory() as session:
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        session.add_all(
            Notification(
                org_id=owner.org_id,
                user_id=owner.id,
                reason=NotificationReason.EVENT_REMINDER,
                calendar_event_id=event_id,
                occurs_at=at,
                created_at=at,
            )
            for at in [old - timedelta(days=n) for n in range(3)] + [young]
        )
        session.add(  # an invitation of long ago is the person's inbox: it stays
            Notification(
                org_id=owner.org_id,
                user_id=owner.id,
                reason=NotificationReason.INVITATION,
                calendar_event_id=event_id,
                created_at=old - timedelta(days=100),
            )
        )
        await session.commit()
    loop = DueLoop(real_db.database, clock=SettableClock(NOW), cleanup_batch=2)
    assert await loop.remove_reminder_notices() == 3
    async with real_db.database.session_factory() as session:
        left = (await session.execute(select(Notification.reason, Notification.occurs_at))).all()
    assert sorted(left, key=str) == sorted(
        [(NotificationReason.INVITATION, None), (NotificationReason.EVENT_REMINDER, young)],
        key=str,
    )
    assert await loop.cleanup_if_due() is not None  # the cleanup runs it too


async def test_the_reminder_cleanup_runs_at_most_hourly(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Re-check M10a (nit A-6): an empty pass walks the calendar notifications, so it
    runs at most every REMINDER_CLEANUP_EVERY_SECONDS, not with every minute's cleanup."""
    seconds = [1000.0]
    monkeypatch.setattr(due_cleanup.time, "monotonic", lambda: seconds[0])
    passes: list[float] = []

    async def counted(self: DueLoop) -> int:
        passes.append(seconds[0])
        return 0

    monkeypatch.setattr(DueLoop, "remove_reminder_notices", counted)
    loop = DueLoop(real_db.database, clock=SettableClock(NOW))
    for at in (1000.0, 1061.0, 4599.0, 4700.0):
        seconds[0] = at
        assert await loop.cleanup_if_due() is not None  # the minute's cleanup runs
    assert passes == [1000.0, 4700.0]
