"""The person of a linked calendar's account is told (plan M10 decisions 7 and 13, task
13c): five failures in a row (`failing`), a refused access (`needs_reconnect`), a kept
conflict and a link that turned too large each renew one `calendar_sync` notification
about the account, ids only; the activity shows it with the account's state now while
the account exists, to its person alone."""

import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import delete, select

from app.core.outbox import EventOutbox
from app.core.pagination import PageParams
from app.modules.calendars.sync import models
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import NotAuthorized, Unavailable
from app.modules.messaging.activity import ActivityService
from app.modules.messaging.activity_repository import ActivityEntry
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_calendar_sync import (
    Linked,
    change,
    clock,
    draft,
    fake,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider, retitled

__all__ = ["clock", "fake"]


async def _told(real_db: RealDb, user_id: uuid.UUID) -> list[Notification]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.reason == NotificationReason.CALENDAR_SYNC,
            )
            .order_by(Notification.id)
        )
        return list(found.all())


async def _activity(real_db: RealDb, user_id: uuid.UUID) -> list[ActivityEntry]:
    async with real_db.database.session_factory() as session:
        actor = await person(session, user_id)
        page = await ActivityService(session).list(actor, PageParams(), only_open=False)
        return [e for e in page.items if e.notification.reason == NotificationReason.CALENDAR_SYNC]


async def test_five_failures_notify_the_person(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", *(Unavailable() for _ in range(6)))
    for _ in range(4):
        await sync(real_db, fake, at, clock)
        clock.advance(timedelta(hours=1))
    assert await _told(real_db, at.user_id) == []
    assert (await sync(real_db, fake, at, clock)).outcome == "failing"
    [told] = await _told(real_db, at.user_id)
    assert told.calendar_account_id == at.account_id and told.read_at is None
    assert (told.conversation_id, told.calendar_event_id) == (None, None)
    clock.advance(timedelta(hours=1))
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"  # still failing
    assert [n.id for n in await _told(real_db, at.user_id)] == [told.id]  # told once
    [entry] = await _activity(real_db, at.user_id)
    shown = entry.calendar_account
    assert shown is not None and shown.id == at.account_id
    assert (shown.provider, shown.state, shown.last_code) == (
        "caldav",
        "failing",
        "calendar_sync.unavailable",
    )
    assert (shown.conflicts, shown.too_large) == (0, 0)


async def test_a_refused_access_notifies_the_person(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", NotAuthorized())
    assert (await sync(real_db, fake, at, clock)).outcome == "needs_reconnect"
    [told] = await _told(real_db, at.user_id)
    assert told.calendar_account_id == at.account_id
    [entry] = await _activity(real_db, at.user_id)
    assert entry.calendar_account is not None
    assert entry.calendar_account.state == "needs_reconnect"
    async with real_db.database.session_factory() as session:
        payloads = (
            await session.scalars(
                select(EventOutbox.payload).where(EventOutbox.type == "notification.created")
            )
        ).all()
    assert {"notification_id", "conversation_id", "message_id", "user_id"} >= set(
        next(p for p in payloads if p["notification_id"] == str(told.id))
    )


async def _conflict(
    real_db: RealDb, fake: FakeCalendarProvider, at: Linked, clock: SettableClock, rid: str, n: int
) -> None:
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title=f"Hier {n}")
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], f"Dort {n}"))
    await sync(real_db, fake, at, clock)


async def test_a_conflict_notifies_the_person_once(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    assert await _told(real_db, at.user_id) == []
    await _conflict(real_db, fake, at, clock, rid, 1)
    [first] = await _told(real_db, at.user_id)
    assert first.calendar_account_id == at.account_id
    await sync(real_db, fake, at, clock)  # nothing new
    assert [n.id for n in await _told(real_db, at.user_id)] == [first.id]
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(Notification, first.id)
        assert row is not None
        row.read_at = datetime.now().astimezone()
    await _conflict(real_db, fake, at, clock, rid, 2)
    [renewed] = await _told(real_db, at.user_id)  # one row, renewed: unread, on top
    assert renewed.id > first.id and renewed.read_at is None
    [entry] = await _activity(real_db, at.user_id)
    assert entry.calendar_account is not None and entry.calendar_account.conflicts == 2


async def test_a_link_that_turns_too_large_notifies_the_person(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(models, "MAX_LINK_EVENTS", 1)
    at = await linked(real_db, fake, clock)
    for n in range(2):
        fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0)))
    assert (await sync(real_db, fake, at, clock)).counts["too_large"] == 1
    [told] = await _told(real_db, at.user_id)
    assert told.calendar_account_id == at.account_id
    [entry] = await _activity(real_db, at.user_id)
    assert entry.calendar_account is not None and entry.calendar_account.too_large == 1


async def test_the_entry_is_its_persons_alone_and_goes_with_the_account(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", NotAuthorized())
    await sync(real_db, fake, at, clock)
    assert len(await _activity(real_db, at.user_id)) == 1
    other = await linked(real_db, fake, clock, email=real_db.owner_email)
    assert await _activity(real_db, other.user_id) == []
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(delete(CalendarAccount).where(CalendarAccount.id == at.account_id))
    assert await _told(real_db, at.user_id) == []  # gone with its account
