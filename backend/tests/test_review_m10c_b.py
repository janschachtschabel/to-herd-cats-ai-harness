"""Proofs of the M10c module review, area B (operations): `review-m10c-m10crb.md`."""

from datetime import timedelta
from typing import Any

import pytest

from app.core.db import Database
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscriptions import SubscriptionService
from app.modules.users.models import User
from app.worker.calendar_fetch import LEASE, CalendarFetch
from tests.factories_calendar import actor_of
from tests.factories_fetch_loop import T0, Team, row_of, subscribed, team
from tests.factories_ical import ics, vevent
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub

FILE = ics(vevent("eins@example.com", "SUMMARY:Eins"))


@pytest.fixture
async def at(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(T0)


def _loop(database: Database, clock: SettableClock, **kw: Any) -> CalendarFetch:
    return CalendarFetch(database, clock=clock, paused=lambda: False, **kw)


async def test_fetch_now_does_not_wait_for_the_lease_of_a_worker_that_stopped(
    real_db: RealDb, at: Team, ics_egress: IcsStub, clock: SettableClock
) -> None:
    """M10c-B-1: a worker that stops (a rollout: `RoundLoop` cancels the round) leaves
    its claimed subscriptions leased for 10 minutes. A moderator's „Jetzt abrufen“
    (`fetch_now`: "due at once and resumes") raises the version and sets
    `next_fetch_at`, but keeps that lease, so no worker takes the row until it ran
    out; an account's change lets its lease go (`sync/changing.changed`, R13c-1)."""
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    database = real_db.database
    async with database.session_factory() as session, session.begin():  # a worker claims it
        [_] = await claim(session, CalendarSubscription, now=clock.now(), lease=LEASE, limit=2)
    # ... and stops before it wrote anything: the lease stands.
    clock.advance(timedelta(minutes=1))
    async with database.session_factory() as session:
        owner = await session.get(User, at.owner_id)
        assert owner is not None
        await SubscriptionService(session, clock).fetch_now(await actor_of(session, owner), sub.id)
        await session.commit()

    await _loop(database, clock).round()  # the restarted worker's next round

    assert len(ics_egress.state.requests("/a.ics")) == 1
    assert (await row_of(real_db, sub.id)).fetched_at == clock.now()
