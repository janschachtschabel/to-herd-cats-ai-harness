"""The linked calendars' sync loop in the worker (plan M10 decision 13, I15, task 13b):
claims with a lease, at most four accounts at once, only active non-guest people
while the switch is on, paused in maintenance, never content in logs or metrics."""

import asyncio
from datetime import timedelta

import pytest
from prometheus_client import generate_latest
from sqlalchemy import update

from app.core.metrics import REGISTRY
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.sync.models import AccountState, CalendarAccount
from app.modules.calendars.sync.provider import Unavailable
from app.modules.users.models import SystemRole, User
from app.worker.calendar_sync import LEASE, SYNC_AT_ONCE, CalendarSync
from app.worker.main import create_worker
from tests.factories_calendar_sync import (
    Linked,
    account_of,
    clock,
    draft,
    fake,
    linked,
    masters,
    switch,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


def _loop(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, **kw: object
) -> CalendarSync:
    return CalendarSync(real_db.database, providers={"caldav": fake}, clock=clock, **kw)  # type: ignore[arg-type]


async def _until(check: object, *, tries: int = 500) -> None:
    for _ in range(tries):
        if check():  # type: ignore[operator]
            return
        await asyncio.sleep(0.01)
    raise AssertionError("never came")


async def _set_user(real_db: RealDb, at: Linked, **values: object) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(update(User).where(User.id == at.user_id).values(**values))


async def test_a_round_syncs_a_due_account_and_counts_its_outcome(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    assert await _loop(real_db, fake, clock).round() is False
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Planung"]
    row = await account_of(real_db, at.account_id)
    assert row.leased_until is None and row.next_sync_at == clock.now() + timedelta(minutes=5)
    assert await _loop(real_db, fake, clock).round() is False  # not due again yet
    assert fake.calls == ["changes"]
    assert isinstance(create_worker(real_db.database).syncing, CalendarSync)


async def test_two_workers_never_sync_one_account_at_once(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    await linked(real_db, fake, clock)
    fake.gate = asyncio.Event()
    first = asyncio.create_task(_loop(real_db, fake, clock).round())
    try:
        await _until(lambda: fake.in_flight == 1)
        assert await _loop(real_db, fake, clock).round() is False
        assert fake.calls == ["changes"]
    finally:
        fake.gate.set()
        await asyncio.wait_for(first, timeout=10)


async def test_a_lost_worker_is_taken_over_after_the_lease(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    async with real_db.database.session_factory() as session, session.begin():
        [(_, lost_until, version)] = await claim(
            session, CalendarAccount, now=clock.now(), lease=LEASE, limit=1
        )
    loop = _loop(real_db, fake, clock)
    assert await loop.round() is False and fake.calls == []  # still leased
    clock.advance(LEASE + timedelta(seconds=1))
    assert await loop.round() is False and fake.calls == ["changes"]
    synced = await account_of(real_db, at.account_id)
    assert synced.leased_until is None and synced.next_sync_at > clock.now()
    late = await loop.one(at.account_id, lost_until, version)  # the lost one wakes up
    assert (late.provider, late.result.outcome) == ("caldav", "lost")
    assert (await account_of(real_db, at.account_id)).next_sync_at == synced.next_sync_at


async def test_at_most_four_accounts_sync_at_once(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    for _ in range(SYNC_AT_ONCE + 1):
        await linked(real_db, fake, clock)
    fake.gate = asyncio.Event()
    loop = _loop(real_db, fake, clock)
    first = asyncio.create_task(loop.round())
    try:
        await _until(lambda: fake.in_flight == SYNC_AT_ONCE)
        await asyncio.sleep(0.05)
        assert fake.most_at_once == SYNC_AT_ONCE == 4
    finally:
        fake.gate.set()
    assert await asyncio.wait_for(first, timeout=10) is True  # more may be due
    assert await loop.round() is False
    assert fake.calls.count("changes") == SYNC_AT_ONCE + 1


@pytest.mark.parametrize(
    "values", [{"is_active": False}, {"system_role": SystemRole.GUEST}], ids=["off", "guest"]
)
async def test_a_deactivated_persons_account_is_not_synced(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, values: dict[str, object]
) -> None:
    at = await linked(real_db, fake, clock)
    await _set_user(real_db, at, **values)
    assert await _loop(real_db, fake, clock).round() is False
    assert fake.calls == [] and (await account_of(real_db, at.account_id)).leased_until is None


async def test_no_account_is_synced_while_the_switch_is_off(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    await switch(real_db, False)
    assert await _loop(real_db, fake, clock).round() is False
    assert fake.calls == []
    await switch(real_db, True)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == at.account_id)
            .values(state=AccountState.NEEDS_RECONNECT)
        )
    assert await _loop(real_db, fake, clock).round() is False  # waits for its person
    assert fake.calls == []
    assert await CalendarSync(real_db.database, providers={}, clock=clock).round() is False


async def test_sync_pauses_in_maintenance(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    assert await _loop(real_db, fake, clock, paused=lambda: True).round() is False
    assert fake.calls == [] and (await account_of(real_db, at.account_id)).leased_until is None
    maintenance = False

    async def begins(_name: str) -> None:
        nonlocal maintenance
        maintenance = True

    fake.before_call = begins
    await _loop(real_db, fake, clock, paused=lambda: maintenance).round()
    assert await masters(real_db, at.calendar_id) == []  # nothing written after the call
    row = await account_of(real_db, at.account_id)
    assert row.leased_until is not None and row.next_sync_at == clock.now()  # runs out


async def test_no_event_content_in_logs_or_metrics(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    secret = "Geheimtermin Übernahme Firma X"
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft(secret, location="Hinterzimmer", description="Kaufpreis 9 Mio"))
    await _loop(real_db, fake, clock).round()
    fake.fail("changes", Unavailable(), RuntimeError(secret))
    for _ in range(2):
        clock.advance(timedelta(hours=1))
        await _loop(real_db, fake, clock).round()
    row = await account_of(real_db, at.account_id)
    assert (row.failures, row.last_code) == (2, "calendar_sync.error")
    metrics = generate_latest(REGISTRY).decode()
    assert 'herd_calendar_sync_rounds_total{outcome="synced",provider="caldav"}' in metrics
    assert 'herd_calendar_sync_events_total{kind="pulled"}' in metrics
    seen = capsys.readouterr()
    for text in (secret, "Hinterzimmer", "Kaufpreis"):
        assert text not in metrics and text not in seen.out and text not in seen.err
