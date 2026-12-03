"""A round's reading, sending and outcome against a provider in memory (plan M10
decisions 12 and 13, task 13b): full reads, the token, the age and size limits, a
split series, transactions around provider calls, failures, link modes and what an
event organised elsewhere lets change."""

from datetime import datetime, timedelta

import pytest
from sqlalchemy import update

from app.core.errors import AppError
from app.modules.calendars.attendee_models import CalendarEventAttendee, Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.reminders import ReminderService
from app.modules.calendars.sync import models
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import AccountState, EventLinkState, LinkMode, LinkStatus
from app.modules.calendars.sync.provider import NotAuthorized, Throttled, Unavailable
from app.worker.upkeep import remove_expired
from tests.factories_calendar_sync import (
    T0,
    account_of,
    change,
    clock,
    conflicts,
    delete,
    draft,
    event_links,
    fake,
    link_of,
    linked,
    make,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider, retitled

__all__ = ["clock", "fake"]  # fixtures


async def test_an_expired_token_reads_everything_without_duplicates(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    for n in range(3):
        fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0)))
    await sync(real_db, fake, at, clock)
    fake.expire(at.remote)
    fake.add(at.remote, draft("Neu"))
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == "synced" and result.counts["full_read"] == 1
    assert sorted(e.title for e in await masters(real_db, at.calendar_id)) == [
        "Neu",
        "T0",
        "T1",
        "T2",
    ]
    assert len(await event_links(real_db, at.link_id)) == 4
    assert (await link_of(real_db, at.link_id)).sync_token is not None


async def test_the_token_is_stored_with_the_last_page_and_a_crash_rereads_without_effect(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.page_size = 2
    for n in range(5):
        fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0)))
    pages = 0

    async def cut_at_the_third(name: str) -> None:
        nonlocal pages
        if name == "changes":
            pages += 1
            if pages == 3:
                raise Unavailable()

    fake.before_call = cut_at_the_third
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"
    assert len(await masters(real_db, at.calendar_id)) == 4  # two pages kept
    cut = await link_of(real_db, at.link_id)
    assert cut.sync_token is None  # but not the token; the next page (review R13b-2)
    assert cut.sync_page == "4"
    fake.before_call = None
    again = await sync(real_db, fake, at, clock)
    assert again.counts["pulled"] == 1 and again.counts["nothing"] == 0  # goes on there
    assert len(await masters(real_db, at.calendar_id)) == 5
    assert len(await event_links(real_db, at.link_id)) == 5
    done = await link_of(real_db, at.link_id)
    assert (done.sync_token, done.sync_page) == ("t5", None)
    fake.expire(at.remote)  # every page read again: nothing changes
    reread = await sync(real_db, fake, at, clock)
    assert (reread.counts["pulled"], reread.counts["nothing"]) == (0, 5)
    assert len(await event_links(real_db, at.link_id)) == 5


async def test_a_full_read_skips_events_that_ended_over_a_year_ago(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Alt", datetime(2025, 10, 1, 10, 0)))
    fake.add(at.remote, draft("Jüngst", datetime(2026, 1, 5, 10, 0)))
    fake.add(at.remote, draft("Reihe", datetime(2020, 3, 2, 9, 0), rrule="FREQ=WEEKLY"))
    result = await sync(real_db, fake, at, clock)
    assert result.counts["too_old"] == 1
    assert sorted(e.title for e in await masters(real_db, at.calendar_id)) == ["Jüngst", "Reihe"]


async def test_a_link_over_twenty_thousand_events_turns_too_large(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert models.MAX_LINK_EVENTS == 20_000
    monkeypatch.setattr(models, "MAX_LINK_EVENTS", 3)
    at = await linked(real_db, fake, clock)
    for n in range(2):
        fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0)))
    await sync(real_db, fake, at, clock)
    await make(real_db, at, "Hier")  # not sent once the link is too large
    for n in range(2):
        fake.add(at.remote, draft(f"U{n}", datetime(2026, 12, 1 + n, 10, 0)))
    fake.calls.clear()
    result = await sync(real_db, fake, at, clock)
    assert result.counts["too_large"] == 1 and "put" not in fake.calls
    assert (await link_of(real_db, at.link_id)).state == LinkStatus.TOO_LARGE
    assert sorted(e.title for e in await masters(real_db, at.calendar_id)) == ["Hier", "T0", "T1"]
    fake.calls.clear()
    await sync(real_db, fake, at, clock)
    assert fake.calls == []  # no longer read


async def test_a_split_series_reaches_the_provider_as_until_plus_one_new_event(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    made = await make(real_db, at, "Reihe", rrule="FREQ=DAILY;COUNT=10")
    await sync(real_db, fake, at, clock)
    await change(
        real_db,
        made,
        scope=Scope.FOLLOWING,
        occurrence="2026-11-27T10:00:00",
        title="Reihe neu",
    )
    result = await sync(real_db, fake, at, clock)
    assert result.counts["pushed"] == 2 and fake.creates == 2
    live = sorted(fake.live(at.remote).values(), key=lambda d: d.series.start)
    assert [d.content.title for d in live] == ["Reihe", "Reihe neu"]
    assert live[0].series.rrule is not None and "UNTIL=" in live[0].series.rrule
    assert live[1].series.start == datetime(2026, 11, 27, 10, 0)
    links = await event_links(real_db, at.link_id)
    assert {link.state for link in links} == {EventLinkState.SYNCED} and len(links) == 2


async def test_no_transaction_is_open_during_a_provider_call(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    held: list[int] = []

    async def count(_name: str) -> None:
        held.append(real_db.database.engine.pool.checkedout())  # type: ignore[attr-defined]

    fake.before_call = count
    rid = fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)  # a read
    made = await make(real_db, at, "Hier")
    await sync(real_db, fake, at, clock)  # a create
    await change(real_db, made, title="Hier neu")
    await sync(real_db, fake, at, clock)  # a write over
    [there] = [e for e in await masters(real_db, at.calendar_id) if e.title == "Dort"]
    await delete(real_db, there.id)
    await sync(real_db, fake, at, clock)  # a deletion
    assert rid not in fake.live(at.remote)
    assert {"changes", "put", "delete"} <= set(fake.calls)
    assert held and set(held) == {0}


async def test_five_failures_set_failing(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", *(Unavailable() for _ in range(5)))
    outcomes = []
    for _ in range(5):
        outcomes.append((await sync(real_db, fake, at, clock)).outcome)
        if len(outcomes) == 4:
            four = await account_of(real_db, at.account_id)
            assert (four.state, four.failures) == (AccountState.ACTIVE, 4)
            assert four.next_sync_at == clock.now() + timedelta(minutes=8)
        clock.advance(timedelta(hours=1))
    assert outcomes == ["failed"] * 4 + ["failing"]
    failing = await account_of(real_db, at.account_id)
    assert (failing.state, failing.last_code) == (AccountState.FAILING, "calendar_sync.unavailable")
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    healed = await account_of(real_db, at.account_id)
    assert (healed.state, healed.failures, healed.last_code) == (AccountState.ACTIVE, 0, None)


async def test_not_authorized_sets_needs_reconnect(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", NotAuthorized())
    assert (await sync(real_db, fake, at, clock)).outcome == "needs_reconnect"
    row = await account_of(real_db, at.account_id)
    assert (row.state, row.last_code) == (
        AccountState.NEEDS_RECONNECT,
        "calendar_sync.not_authorized",
    )


async def test_throttling_waits_as_told(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Throttled(timedelta(minutes=7)))
    assert (await sync(real_db, fake, at, clock)).outcome == "throttled"
    row = await account_of(real_db, at.account_id)
    assert (row.next_sync_at, row.failures, row.state) == (
        T0 + timedelta(minutes=7),
        0,
        AccountState.ACTIVE,
    )


@pytest.mark.parametrize("mode", [LinkMode.READ_ONLY, LinkMode.BUSY_ONLY])
async def test_read_only_and_busy_only_links_never_push(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, mode: LinkMode
) -> None:
    at = await linked(real_db, fake, clock, mode=mode)
    rid = fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        when = Times(
            starts_at=datetime(2026, 11, 24, 9, 0, tzinfo=T0.tzinfo),
            ends_at=datetime(2026, 11, 24, 10, 0, tzinfo=T0.tzinfo),
            tzid="Europe/Berlin",
            rrule=None,
        )
        with pytest.raises(AppError) as refused:
            await EventService(session).create(actor, at.calendar_id, NewEvent("Hier", when))
        assert refused.value.code == "calendar.read_only"
    [event] = await masters(real_db, at.calendar_id)
    with pytest.raises(AppError) as refused:
        await change(real_db, event.id, busy=False)
    assert refused.value.code == "calendar.read_only"
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Dort neu"))
    fake.calls.clear()
    await sync(real_db, fake, at, clock)
    assert fake.calls == ["changes"]


async def test_busy_only_stores_no_content(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock, mode=LinkMode.BUSY_ONLY)
    rid = fake.add(
        at.remote, draft("Arzt", location="Praxis Dr. Weh", description="Befund besprechen")
    )
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    assert (event.title, event.location, event.description) == ("", "", "")
    assert event.busy and event.starts_at == datetime(2026, 11, 23, 9, 0, tzinfo=T0.tzinfo)
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Zahnarzt"))
    result = await sync(real_db, fake, at, clock)  # a new title is nothing to store
    assert result.counts["pulled"] == 0 and result.counts["nothing"] == 1


async def test_conflicts_are_removed_after_thirty_days(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Hier")
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Dort"))
    await sync(real_db, fake, at, clock)
    [kept] = await conflicts(real_db)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarSyncConflict).values(created_at=T0 - timedelta(days=29))
        )
        assert await remove_expired(session, "calendar_sync_conflict", T0, 10) == 0
        await session.execute(
            update(CalendarSyncConflict).values(created_at=T0 - timedelta(days=31))
        )
        assert await remove_expired(session, "calendar_sync_conflict", T0, 10) == 1
    assert kept.kept["event"]["title"] == "Hier" and await conflicts(real_db) == []


async def test_an_event_organised_elsewhere_is_read_only_except_my_response_reminders_and_busy(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Von Chefin"), organiser_is_self=False)
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    [link] = await event_links(real_db, at.link_id)
    assert not link.organiser_is_self
    for refused_write in (
        change(real_db, event.id, title="Meins"),
        change(real_db, event.id, busy=False, location="Anderswo"),
        delete(real_db, event.id),
    ):
        with pytest.raises(AppError) as refused:
            await refused_write
        assert (refused.value.status_code, refused.value.code) == (
            409,
            "event.organised_elsewhere",
        )
    await change(real_db, event.id, busy=False)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(CalendarEvent, event.id)
        assert row is not None and not row.busy
        session.add(
            CalendarEventAttendee(
                org_id=row.org_id,
                event_id=row.id,
                principal_type="user",
                principal_id=at.user_id,
            )
        )
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        row = await session.get(CalendarEvent, event.id)
        assert row is not None
        await ReminderService(session).set(actor, event.id, [30], version=row.version)
        answered = await InvitationService(session).respond(
            actor, event.id, Response.ACCEPTED, version=row.version
        )
        assert answered.attendee.response == Response.ACCEPTED
