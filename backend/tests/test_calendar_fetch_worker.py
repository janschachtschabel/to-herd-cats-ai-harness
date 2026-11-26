"""The fetch loop in the worker (plan M10 task 8b, I8): a loop of its own beside the due
loop, so a host that never answers holds back no reminder, and the worker serves it."""

import asyncio
from typing import Any

import pytest

from app.core.db import Database
from app.worker.calendar_due import CalendarDue
from app.worker.calendar_fetch import CalendarFetch
from app.worker.dispatcher import Dispatcher
from app.worker.main import Worker, create_worker
from app.worker.registry import HandlerRegistry
from tests.factories_fetch_loop import T0, Team, row_of, subscribed, team
from tests.factories_ical import ics, vevent
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub
from tests.test_calendar_due_loop import DUE, _events


@pytest.fixture
async def at(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


def _loop(database: Database, clock: SettableClock, **kw: Any) -> CalendarFetch:
    return CalendarFetch(database, clock=clock, paused=lambda: False, **kw)


async def test_a_hanging_subscription_host_delays_no_reminder(
    real_db: RealDb, at: Team, ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _events(real_db, 1, monkeypatch)
    clock = SettableClock(DUE)
    ics_egress.state.serve("/hang.ics", Answer(hang=True))
    sub = await subscribed(real_db, at, ics_egress, "/hang.ics", clock)
    fetching = asyncio.create_task(_loop(real_db.database, clock).round())
    for _ in range(500):
        if ics_egress.state.requests("/hang.ics"):
            break
        await asyncio.sleep(0.02)
    assert ics_egress.state.requests("/hang.ics"), "the fetch never reached the host"

    fired = await CalendarDue(real_db.database, clock=clock, paused=lambda: False).fire_one()
    assert fired is not None and fired.outcome == "sent"
    assert not fetching.done()  # still waiting on its host
    ics_egress.state.reset()  # the host answers at last (503)
    await asyncio.wait_for(fetching, timeout=30)
    assert (await row_of(real_db, sub.id)).last_code == "subscription.http_503"


async def test_a_stopping_worker_does_not_wait_for_a_hanging_host(
    real_db: RealDb, at: Team, ics_egress: IcsStub
) -> None:
    clock = SettableClock(T0)
    ics_egress.state.serve("/hang.ics", Answer(hang=True))
    sub = await subscribed(real_db, at, ics_egress, "/hang.ics", clock)
    stop = asyncio.Event()
    serving = asyncio.create_task(_loop(real_db.database, clock).serve(stop))
    for _ in range(500):
        if ics_egress.state.requests("/hang.ics"):
            break
        await asyncio.sleep(0.02)
    assert ics_egress.state.requests("/hang.ics"), "the fetch never reached the host"
    stop.set()
    await asyncio.wait_for(serving, timeout=5)  # the fetch's 90 s are not waited for
    row = await row_of(real_db, sub.id)
    assert (row.fetched_at, row.failures, row.last_code) == (None, 0, None)
    assert row.leased_until is not None  # runs out; then any worker takes it again


async def test_the_worker_serves_the_fetch_loop(
    real_db: RealDb, at: Team, ics_egress: IcsStub
) -> None:
    assert isinstance(create_worker(real_db.database).fetching, CalendarFetch)
    clock = SettableClock(T0)
    ics_egress.state.serve("/a.ics", Answer(body=ics(vevent("a@example.com", "SUMMARY:A"))))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    worker = Worker(
        Dispatcher(real_db.database, HandlerRegistry()), fetching=_loop(real_db.database, clock)
    )
    task = asyncio.create_task(worker.serve())
    try:
        for _ in range(200):
            if (await row_of(real_db, sub.id)).fetched_at is not None:
                break
            await asyncio.sleep(0.05)
    finally:
        worker.should_exit = True
        await asyncio.wait_for(task, timeout=10)
    assert (await row_of(real_db, sub.id)).fetched_at == T0
