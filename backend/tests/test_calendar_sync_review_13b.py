"""Review of M10 task 13b (ids R13b-<n>, `.superpowers/sdd/m10/review-task-13b.md`):
each test states what should hold and fails on 4d499a7."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update

from app.modules.calendars.event_models import EventVisibility
from app.modules.calendars.event_times import Times
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.sync import marks
from app.modules.calendars.sync.engine import sync_account
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import (
    Access,
    Changes,
    LinkState,
    OutItem,
    Stored,
    Throttled,
    Unavailable,
)
from app.modules.calendars.sync.reconcile import Action, Base, Local, Remote, decide
from app.modules.users.models import User
from app.worker.calendar_sync import LEASE
from tests.factories_calendar_sync import (
    T0,
    account_of,
    change,
    clock,
    conflicts,
    draft,
    drain,
    fake,
    linked,
    make,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures

WHEN = Times(
    starts_at=datetime(2026, 11, 24, 9, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 24, 10, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
    rrule=None,
)


async def test_r13b_1_another_persons_private_event_is_never_sent_to_her_provider(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """An admin (the named way) makes a private event of her own in the member's
    linked calendar: the member sees it as busy only, so her provider must not get
    its content either."""
    at = await linked(real_db, fake, clock)
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        actor = await person(session, owner.id)
        calendar = await session.get(Calendar, at.calendar_id)
        assert calendar is not None
        calendar.kind = CalendarKind.LOCAL  # written before review M10b-A-4 refused it
        await session.flush()
        await EventService(session).create(
            actor,
            at.calendar_id,
            NewEvent("Kündigung Real member", WHEN, visibility=EventVisibility.PRIVATE),
        )
        calendar.kind = CalendarKind.EXTERNAL
    await drain(real_db)
    await sync(real_db, fake, at, clock)
    sent = [d.content.title for d in fake.live(at.remote).values()]
    assert "Kündigung Real member" not in sent


class Endless(FakeCalendarProvider):
    """A provider whose read never ends (hostile, or a broken paging)."""

    def __init__(self, clock: SettableClock) -> None:
        super().__init__()
        self.clock = clock
        self.pages = 0

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
        self.pages += 1
        if self.pages > 40:
            raise AssertionError("the round never stopped")
        self.clock.advance(timedelta(minutes=1))
        return Changes([], next_page=str(self.pages))


async def test_r13b_2_a_read_that_outlives_its_lease_stops(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """The lease is not renewed; the module says a round past it stops at its next
    write. With one worker nobody takes the lease over, and the round goes on."""
    at = await linked(real_db, fake, clock)
    until = clock.now() + LEASE
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == at.account_id)
            .values(leased_until=until)
        )
    endless = Endless(clock)
    endless.calendar(at.remote)
    result = await sync_account(
        real_db.database, at.account_id, endless, clock, until=until, version=1
    )
    assert result.outcome == "lost"
    assert endless.pages <= 12


async def test_r13b_3_two_remote_objects_with_one_uid_do_not_fail_every_round(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Eins", uid="same@remote.example.com"))
    fake.add(at.remote, draft("Zwei", uid="same@remote.example.com"))
    fake.add(at.remote, draft("Drei"))
    outcomes = [(await sync(real_db, fake, at, clock)).outcome for _ in range(2)]
    assert outcomes == ["synced", "synced"]
    assert "Drei" in [e.title for e in await masters(real_db, at.calendar_id)]


async def test_r13b_3_an_oversized_etag_does_not_fail_every_round(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Lang"))
    fake.remote[at.remote].objects[rid].etag = '"' + "e" * 400 + '"'
    fake.add(at.remote, draft("Gut"))
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    assert "Gut" in [e.title for e in await masters(real_db, at.calendar_id)]


async def test_r13b_4_a_change_here_does_not_cut_the_providers_wait_short(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Throttled(timedelta(hours=1)))
    assert (await sync(real_db, fake, at, clock)).outcome == "throttled"
    clock.advance(timedelta(minutes=1))
    await make(real_db, at, "Hier")
    assert (await account_of(real_db, at.account_id)).next_sync_at == T0 + timedelta(hours=1)


def test_r13b_5_an_unchanged_etag_is_no_remote_change() -> None:
    """Decision 14 judges the remote side by its ETag. The ETag our own send got back
    is still the object's: it did not change there, whatever hash its echo has."""
    base = Base(b"sent", '"7"')
    echo = Remote('"7"', b"as the server rewrote it")
    assert decide(base, Local(b"changed here"), echo) is Action.PUSH


class Rewriting(FakeCalendarProvider):
    """A server that stores what it is sent in its own form (drops the place)."""

    async def put(
        self, access: Access, link: LinkState, item: OutItem, *, etag: str | None
    ) -> Stored:
        bare = replace(item.draft, content=replace(item.draft.content, location=""))
        return await super().put(access, link, replace(item, draft=bare), etag=etag)


async def test_r13b_5_an_edit_after_a_send_to_a_rewriting_server_is_no_conflict(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    provider = Rewriting()
    at = await linked(real_db, provider, clock)
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        made = await EventService(session).create(
            actor, at.calendar_id, NewEvent("Hier", WHEN, location="Raum 1")
        )
        made_id = made.id
    await drain(real_db)
    await sync(real_db, provider, at, clock)  # sent; the server keeps it without place
    await change(real_db, made_id, title="Hier neu")
    await sync(real_db, provider, at, clock)
    assert await conflicts(real_db) == []
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Hier neu"]


async def test_r13b_6_an_edit_after_a_lost_answer_does_not_lose_against_its_own_echo(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.modules.calendars.sync import push

    at = await linked(real_db, fake, clock)
    made = await make(real_db, at, "Einmal")

    async def lost(*_args: object) -> None:
        raise RuntimeError("worker lost")

    sent = push._sent
    monkeypatch.setattr(push, "_sent", lost)
    await sync(real_db, fake, at, clock)
    monkeypatch.setattr(push, "_sent", sent)
    await change(real_db, made, title="Einmal, verbessert")
    await sync(real_db, fake, at, clock)
    await sync(real_db, fake, at, clock)
    assert await conflicts(real_db) == []
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Einmal, verbessert"]


async def test_r13b_7_a_long_failure_code_still_ends_the_round(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Unavailable("calendar_sync." + "x" * 80))
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"


async def _reminders(real_db: RealDb) -> list[int]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(select(CalendarEventReminder.minutes))
        return sorted(found.all())


async def test_r13b_8_a_remote_change_keeps_the_reminders_she_set_here(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """Reminders are not reconciled (not in the hash, never sent): what she set here
    must not be replaced by the provider's alarms on the next unrelated remote change."""
    from app.modules.calendars.reminders import ReminderService

    at = await linked(real_db, fake, clock)
    first = replace(draft("Dort", datetime(2027, 3, 1, 10, 0)), alarms=(15,))
    rid = fake.add(at.remote, first)
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        await ReminderService(session).set(actor, event.id, [60], version=event.version)
    assert await _reminders(real_db) == [60]
    fake.edit(at.remote, rid, replace(first, content=replace(first.content, title="Dort 2")))
    await sync(real_db, fake, at, clock)
    assert await _reminders(real_db) == [60]


async def test_r13b_9_a_change_here_still_goes_out_after_the_server_rewrote_the_object(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """Changed here, and the server gave the same content a new ETag: the read decides
    to send but keeps the old ETag, so every send fails its `If-Match` and no later
    read mentions the object again."""
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Dort, von hier")
    fake.rewrite(at.remote, rid)
    for _ in range(3):
        await sync(real_db, fake, at, clock)
    assert fake.live(at.remote)[rid].content.title == "Dort, von hier"
