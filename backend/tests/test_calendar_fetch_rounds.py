"""The fetch loop's rounds after the review of M10 task 8b: the ETag kept only for a
file written whole (R8b-7), a first empty answer counted as `unchanged`; a round
that awaits every fetch (R8b-5); nothing written once maintenance began (R8b-6);
removing waits for a running write (re-check RC8b-1)."""

import asyncio
import hashlib
import uuid
from typing import Any

import pytest
from sqlalchemy import func, select

from app.core.db import Database
from app.core.metrics import REGISTRY
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.models import Calendar
from app.modules.calendars.subscription_fetch import fetch
from app.modules.calendars.subscription_import import mirror
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscription_repository import FetchRepository
from app.worker import calendar_fetch
from app.worker.calendar_fetch import CalendarFetch
from tests.factories import login
from tests.factories_fetch_loop import T0, Team, row_of, subscribed, team
from tests.factories_ical import ics, vevent
from tests.real_db import RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub

FILE = ics(vevent("eins@example.com", "SUMMARY:Eins"), vevent("zwei@example.com", "SUMMARY:Zwei"))


def _counted(outcome: str) -> float:
    labels = {"outcome": outcome}
    return REGISTRY.get_sample_value("herd_calendar_subscription_fetches_total", labels) or 0.0


@pytest.fixture
async def at(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(T0)


def _loop(database: Database, clock: SettableClock, **kw: Any) -> CalendarFetch:
    return CalendarFetch(database, clock=clock, paused=lambda: False, **kw)


async def test_the_etag_is_kept_only_for_a_file_written_whole(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    hourly = vevent("stunde@example.com", "RRULE:FREQ=HOURLY")
    ics_egress.state.serve("/a.ics", Answer(body=ics(hourly), headers={"etag": '"v1"'}))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    loop = _loop(real_db.database, clock)
    await loop.round()
    row = await row_of(real_db, sub.id)
    assert (row.etag, row.fetched_at) == (None, T0)  # an event left out: read whole again
    assert row.body_sha256 is None  # nor is its body remembered (review M10a, B-6)

    clock.advance(row.next_fetch_at - T0)
    ics_egress.state.serve("/a.ics", Answer(body=FILE, headers={"etag": '"v2"'}))
    await loop.round()
    assert ics_egress.state.requests("/a.ics")[-1].get("if-none-match") is None
    row = await row_of(real_db, sub.id)
    assert (row.etag, row.body_sha256) == ('"v2"', hashlib.sha256(FILE).digest())


async def test_the_same_body_again_is_unchanged_and_not_read(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    """Module review M10a, B-6: a body equal to the last one written whole (no ETag
    needed) is neither parsed nor written: `unchanged`."""
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    loop = _loop(real_db.database, clock)
    await loop.round()
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.scalar(
            select(CalendarEvent).where(
                CalendarEvent.calendar_id == sub.calendar_id, CalendarEvent.title == "Eins"
            )
        )
        assert event is not None
        event.title = "Von Hand"  # what a write would put back
    clock.advance((await row_of(real_db, sub.id)).next_fetch_at - T0)
    unchanged = _counted("unchanged")
    await loop.round()
    row = await row_of(real_db, sub.id)
    assert (row.fetched_at, _counted("unchanged")) == (clock.now(), unchanged + 1)
    async with real_db.database.session_factory() as session:
        titles = await session.scalars(
            select(CalendarEvent.title).where(CalendarEvent.calendar_id == sub.calendar_id)
        )
        assert sorted(titles) == ["Von Hand", "Zwei"]


async def test_a_first_empty_answer_is_counted_unchanged_and_keeps_no_etag(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=FILE, headers={"etag": '"v1"'}))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    loop = _loop(real_db.database, clock)
    await loop.round()
    clock.advance((await row_of(real_db, sub.id)).next_fetch_at - T0)
    ics_egress.state.serve("/a.ics", Answer(body=ics(), headers={"etag": '"v2"'}))
    unchanged = _counted("unchanged")
    await loop.round()
    row = await row_of(real_db, sub.id)
    assert (row.etag, row.answered_empty, row.fetched_at) == (None, True, clock.now())
    assert _counted("unchanged") == unchanged + 1


async def test_a_round_awaits_every_fetch_even_when_one_raises(
    real_db: RealDb,
    at: Team,
    ics_egress: IcsStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R8b-5: a database error in one fetch leaves no sibling running unawaited."""
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    ics_egress.state.serve("/b.ics", Answer(body=FILE))
    broken = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    sound = await subscribed(real_db, at, ics_egress, "/b.ics", clock)
    original = FetchRepository.to_fetch

    async def failing(self: FetchRepository, subscription_id: uuid.UUID, version: int) -> Any:
        if subscription_id == broken.id:
            raise RuntimeError("database gone")
        return await original(self, subscription_id, version)

    async def slow(url: str, **kw: Any) -> Any:
        await asyncio.sleep(0.2)  # still fetching when its sibling raises
        return await fetch(url, **kw)

    monkeypatch.setattr(FetchRepository, "to_fetch", failing)
    before = asyncio.all_tasks()
    fetched = _counted("fetched")
    with pytest.raises(RuntimeError):
        await _loop(real_db.database, clock, fetcher=slow).round()
    assert asyncio.all_tasks() <= before  # nothing of the round still runs
    assert (await row_of(real_db, sound.id)).fetched_at == T0
    assert _counted("fetched") == fetched + 1
    assert (await row_of(real_db, broken.id)).leased_until is not None  # heals by its lease


@pytest.mark.parametrize("answer", [Answer(body=FILE), Answer(status=500)])
async def test_maintenance_begun_during_a_fetch_writes_nothing(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock, answer: Answer
) -> None:
    """R8b-6: the result and the failure alike; the row is left to its lease."""
    ics_egress.state.serve("/a.ics", answer)
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    maintenance = [False]

    async def meanwhile(url: str, **kw: Any) -> Any:
        maintenance[0] = True
        return await fetch(url, **kw)

    loop = CalendarFetch(
        real_db.database, clock=clock, paused=lambda: maintenance[0], fetcher=meanwhile
    )
    await loop.round()
    row = await row_of(real_db, sub.id)
    assert (row.fetched_at, row.failures, row.last_code) == (None, 0, None)
    assert row.leased_until is not None
    async with real_db.database.session_factory() as session:
        written = await session.scalar(
            select(func.count())
            .select_from(CalendarEvent)
            .where(CalendarEvent.calendar_id == sub.calendar_id)
        )
    assert written == 0


async def test_removing_a_subscription_waits_for_its_running_write(
    real_db: RealDb,
    at: Team,
    ics_egress: IcsStub,
    clock: SettableClock,
    make_real_client: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RC8b-1: `remove` locks the calendar before the subscription, as every path
    does, so it waits for a running write (which holds the calendar `FOR SHARE`)."""
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    reached, go = asyncio.Event(), asyncio.Event()

    async def held_back(*args: Any) -> Any:
        reached.set()
        await go.wait()
        return await mirror(*args)

    monkeypatch.setattr(calendar_fetch, "mirror", held_back)
    async with real_db.database.session_factory() as session, session.begin():
        [(_, until, version)] = await claim(
            session, CalendarSubscription, now=clock.now(), lease=calendar_fetch.LEASE, limit=1
        )
    one = asyncio.create_task(_loop(real_db.database, clock).one(sub.id, until, version))
    await asyncio.wait_for(reached.wait(), timeout=10)
    removing = asyncio.create_task(
        owner.delete(f"/api/calendar-subscriptions/{sub.id}", params={"version": 1})
    )
    await waiting_for_locks(real_db, 1)  # it waits on the calendar the write holds
    go.set()
    answer, outcome = await asyncio.gather(removing, one)
    assert (answer.status_code, outcome) == (204, "fetched"), answer.text
    async with real_db.database.session_factory() as session:
        assert await session.get(CalendarSubscription, sub.id) is None


async def test_removing_takes_the_calendar_before_the_subscription(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock, make_real_client: Any
) -> None:
    """RC8b-1: while the calendar is held (an archive, a new zone), `remove` waits
    for it holding nothing of the subscription, so the two never wait in a circle."""
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    async with real_db.database.session_factory() as holder, holder.begin():
        await holder.execute(
            select(Calendar.id).where(Calendar.id == sub.calendar_id).with_for_update()
        )
        removing = asyncio.create_task(
            owner.delete(f"/api/calendar-subscriptions/{sub.id}", params={"version": 1})
        )
        await waiting_for_locks(real_db, 1)
        async with real_db.database.session_factory() as other, other.begin():
            free = await other.execute(
                select(CalendarSubscription.id)
                .where(CalendarSubscription.id == sub.id)
                .with_for_update(nowait=True)
            )
            assert free.scalar_one() == sub.id
    assert (await removing).status_code == 204
