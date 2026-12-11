"""The subscriptions' fetch loop under real commits (plan M10 task 8b, decision 11, I8):
no transaction and no pooled connection while a host answers, one fetch of a row at a
time across loops, an unchanged file not read again, failures kept as codes with a
backoff, the fifth in a row pausing the subscription and telling its moderators, and
nothing in maintenance."""

import asyncio
import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select, text

from app.core.config import get_settings
from app.core.db import Database
from app.core.metrics import REGISTRY
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.subscription_fetch import fetch
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscriptions import SubscriptionService
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.users.models import User
from app.worker.calendar_fetch import LEASE, CalendarFetch
from tests.factories import login
from tests.factories_calendar import actor_of
from tests.factories_fetch_loop import T0, Team, row_of, subscribed, team
from tests.factories_ical import ics, vevent
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub

FILE = ics(vevent("eins@example.com", "SUMMARY:Eins"), vevent("zwei@example.com", "SUMMARY:Zwei"))


def _counted(outcome: str) -> float:
    labels = {"outcome": outcome}
    return REGISTRY.get_sample_value("herd_calendar_subscription_fetches_total", labels) or 0.0


async def _events(real_db: RealDb, calendar_id: uuid.UUID) -> list[str | None]:
    async with real_db.database.session_factory() as session:
        rows = await session.scalars(
            select(CalendarEvent.title)
            .where(CalendarEvent.calendar_id == calendar_id, CalendarEvent.deleted_at.is_(None))
            .order_by(CalendarEvent.title)
        )
        return list(rows)


@pytest.fixture
async def at(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(T0)


def _loop(database: Database, clock: SettableClock, **kw: Any) -> CalendarFetch:
    return CalendarFetch(database, clock=clock, paused=lambda: False, **kw)


async def test_a_round_fills_the_calendar_and_an_unchanged_file_is_not_read_again(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE, headers={"etag": '"v1"'}))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    fetched, unchanged = _counted("fetched"), _counted("not_modified")
    loop = _loop(real_db.database, clock)
    assert await loop.round() is False  # one claimed of FETCH_AT_ONCE: no more due
    row = await row_of(real_db, sub.id)
    assert (row.etag, row.fetched_at, row.failures, row.leased_until) == ('"v1"', T0, 0, None)
    assert row.next_fetch_at == T0 + timedelta(minutes=60)
    assert await _events(real_db, sub.calendar_id) == ["Eins", "Zwei"]
    assert _counted("fetched") == fetched + 1

    assert await loop.round() is False and len(ics_egress.state.requests("/a.ics")) == 1
    clock.advance(timedelta(minutes=60))
    ics_egress.state.serve("/a.ics", Answer(status=304))
    await loop.round()
    [_, again] = ics_egress.state.requests("/a.ics")
    assert again["if-none-match"] == '"v1"'
    assert _counted("not_modified") == unchanged + 1
    row = await row_of(real_db, sub.id)
    assert (row.etag, row.fetched_at) == ('"v1"', clock.now())
    assert await _events(real_db, sub.calendar_id) == ["Eins", "Zwei"]


async def test_no_transaction_is_open_during_a_fetch(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    database = Database(get_settings().test_database_url)
    held: list[int] = []

    async def watched(url: str, **kw: Any) -> Any:
        held.append(database.engine.pool.checkedout())  # type: ignore[attr-defined]
        return await fetch(url, **kw)

    try:
        await _loop(database, clock, fetcher=watched).round()
    finally:
        await database.dispose()
    assert held == [0]
    assert await _events(real_db, sub.calendar_id) == ["Eins", "Zwei"]


async def test_two_loops_never_fetch_one_subscription_at_once(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    databases = [Database(get_settings().test_database_url) for _ in range(2)]
    started = asyncio.Event()
    go = asyncio.Event()

    async def slow(url: str, **kw: Any) -> Any:
        started.set()
        await go.wait()
        return await fetch(url, **kw)

    try:
        first = asyncio.create_task(_loop(databases[0], clock, fetcher=slow).round())
        await asyncio.wait_for(started.wait(), timeout=10)
        assert await _loop(databases[1], clock, fetcher=slow).round() is False
        go.set()
        await first
    finally:
        for database in databases:
            await database.dispose()
    assert len(ics_egress.state.requests("/a.ics")) == 1


async def test_a_failure_is_stored_as_a_code_never_as_the_answers_text(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(status=500, body=b"Fehler: secret-internal-text"))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    await _loop(real_db.database, clock).round()
    row = await row_of(real_db, sub.id)
    assert (row.last_code, row.failures, row.paused_at) == ("subscription.http_500", 1, None)
    assert row.next_fetch_at == T0 + timedelta(minutes=5)
    async with real_db.database.session_factory() as session:
        stored = await session.scalars(
            text("SELECT row_to_json(s)::text FROM calendar_subscription s")
        )
        assert [r for r in stored if "secret-internal-text" in r] == []


async def test_a_failed_fetch_logs_its_ids_and_code_only(
    real_db: RealDb,
    at: Team,
    ics_egress: IcsStub,
    clock: SettableClock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Review R21-6: each failed fetch logs one line, the subscription's id, the outcome
    and the code; never the address or the answer."""
    ics_egress.state.serve("/a.ics", Answer(status=503, body=b"secret-internal-text"))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    with caplog.at_level("INFO"):
        await _loop(real_db.database, clock).round()
    [line] = [r for r in caplog.records if r.getMessage() == "calendar.fetch_round_failed"]
    shown = {k: getattr(line, k) for k in ("subscription_id", "outcome", "code")}
    assert shown == {
        "subscription_id": str(sub.id),
        "outcome": "failed",
        "code": "subscription.http_503",
    }
    ours = [r for r in caplog.records if r.name.startswith("app.")]  # not the stub's own
    logged = " ".join(f"{r.getMessage()} {r.__dict__}" for r in ours)
    assert "secret-internal-text" not in logged and "/a.ics" not in logged


async def test_an_oversized_answer_is_cut_off_and_counted(
    real_db: RealDb,
    at: Team,
    ics_egress: IcsStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "calendar_import_max_bytes", 1024)
    big = ics(*(vevent(f"x{n}@example.com", "SUMMARY:Groß") for n in range(40)))
    ics_egress.state.serve("/a.ics", Answer(body=big, packed="gzip"))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    failed = _counted("failed")
    await _loop(real_db.database, clock).round()
    assert (await row_of(real_db, sub.id)).last_code == "subscription.too_large"
    assert _counted("failed") == failed + 1
    assert await _events(real_db, sub.calendar_id) == []


async def test_five_failures_pause_the_subscription_and_notify_its_moderators(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock, make_real_client: Any
) -> None:
    ics_egress.state.serve("/a.ics", Answer(status=404))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    loop = _loop(real_db.database, clock)
    paused = _counted("paused")
    waits = []
    for _ in range(5):
        await loop.round()
        row = await row_of(real_db, sub.id)
        waits.append(row.next_fetch_at - clock.now())
        clock.advance(row.next_fetch_at - clock.now())
    assert waits == [timedelta(minutes=m) for m in (5, 10, 20, 40, 60)]
    assert (row.failures, row.paused_at, row.version) == (5, clock.now() - waits[-1], 2)
    assert _counted("paused") == paused + 1
    await loop.round()  # paused: never fetched again
    assert len(ics_egress.state.requests("/a.ics")) == 5

    async with real_db.database.session_factory() as session:
        told = await session.scalars(
            select(Notification.user_id).where(
                Notification.reason == NotificationReason.CALENDAR_PAUSED,
                Notification.calendar_subscription_id == sub.id,
            )
        )
        assert list(told) == [at.owner_id]
    for email, seen in ((real_db.owner_email, 1), (real_db.member_email, 0)):
        client = await make_real_client(csrf=True)
        await login(client, email)
        items = (await client.get("/api/activity")).json()["items"]
        entries = [i for i in items if i["reason"] == "calendar_paused"]
        assert len(entries) == seen
        if seen:
            assert entries[0]["calendar_subscription"] == {
                "id": str(sub.id),
                "calendar_id": str(sub.calendar_id),
                "space_id": str(at.space_id),
                "host": "ics.test",
                "paused": True,
            }


async def test_fetching_pauses_in_maintenance(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    loop = CalendarFetch(real_db.database, clock=clock, paused=lambda: True)
    assert await loop.round() is False
    assert ics_egress.state.requests("/a.ics") == []
    assert (await row_of(real_db, sub.id)).leased_until is None


async def test_a_fetch_that_outlived_its_lease_or_a_change_writes_nothing(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)

    async def changed(url: str, **kw: Any) -> Any:
        async with real_db.database.session_factory() as session, session.begin():
            row = await session.get(CalendarSubscription, sub.id)
            assert row is not None
            row.version += 1  # a moderator's change meanwhile
        return await fetch(url, **kw)

    await _loop(real_db.database, clock, fetcher=changed).round()
    row = await row_of(real_db, sub.id)
    assert (row.fetched_at, row.leased_until, row.version) == (None, None, 2)
    assert await _events(real_db, sub.calendar_id) == []

    loop = _loop(real_db.database, clock)
    assert await loop.one(sub.id, clock.now() + timedelta(minutes=3), 2) is None  # not our lease
    assert (await row_of(real_db, sub.id)).fetched_at is None


async def test_a_row_changed_since_its_claim_is_let_go_at_once(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    """Re-check M10a (nit B-3): a row `to_fetch` refuses (changed since its claim)
    gives its lease back, so the moderator's new address is fetched in the next round,
    not after the lease ran out."""
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    ics_egress.state.serve("/b.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    database = real_db.database
    async with database.session_factory() as session, session.begin():
        [(claimed, until, version)] = await claim(
            session, CalendarSubscription, now=clock.now(), lease=LEASE, limit=2
        )
    async with database.session_factory() as session:
        owner = await session.get(User, at.owner_id)
        assert owner is not None
        actor = await actor_of(session, owner)
        await SubscriptionService(session, clock).update(
            actor, sub.id, version, url=ics_egress.url("/b.ics")
        )
        await session.commit()

    assert await _loop(database, clock).one(claimed, until, version) is None

    assert (await row_of(real_db, sub.id)).leased_until is None
    async with database.session_factory() as session, session.begin():
        again = await claim(session, CalendarSubscription, now=clock.now(), lease=LEASE, limit=2)
    assert [row[0] for row in again] == [sub.id]
