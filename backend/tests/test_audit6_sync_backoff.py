"""AU6-1: a round of an account that failed for days still ends as a failure (its
backoff's doublings are bounded), instead of raising and leaving its lease behind."""

from datetime import timedelta

import pytest

from app.modules.calendars.sync.models import AccountState, CalendarAccount
from app.modules.calendars.sync.provider import Unavailable
from tests.factories_calendar_sync import account_of, clock, fake, linked, sync
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]


@pytest.mark.parametrize("failures", [30, 45, 2000])
async def test_an_account_failing_for_days_keeps_its_hourly_backoff(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, failures: int
) -> None:
    at = await linked(real_db, fake, clock)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(CalendarAccount, at.account_id)
        assert row is not None
        row.failures, row.state = failures, AccountState.FAILING
    fake.fail("changes", Unavailable("calendar_sync.http_500"))

    result = await sync(real_db, fake, at, clock)

    assert result.outcome == "failed"
    after = await account_of(real_db, at.account_id)
    assert after.failures == failures + 1
    assert after.next_sync_at == clock.now() + timedelta(hours=1)
