"""The earliest a linked account may be asked again (review R13b-4,
`calendar_account.not_before`): a provider's wait and a failure's backoff hold
against a change here; once over, a change goes out at once again."""

from datetime import timedelta

import pytest

from app.modules.calendars.sync import marks
from app.modules.calendars.sync.provider import Throttled, Unavailable
from tests.factories_calendar_sync import T0, account_of, clock, fake, linked, make, sync
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def test_a_change_during_a_backoff_waits_for_it(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Unavailable(), Unavailable())
    await sync(real_db, fake, at, clock)
    clock.advance(timedelta(minutes=1))
    await sync(real_db, fake, at, clock)  # the second failure: backed off 2 minutes
    row = await account_of(real_db, at.account_id)
    assert row.not_before == row.next_sync_at == T0 + timedelta(minutes=3)
    await make(real_db, at, "Hier")
    assert (await account_of(real_db, at.account_id)).next_sync_at == T0 + timedelta(minutes=3)


async def test_once_the_wait_is_over_a_change_goes_out_at_once(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Throttled(timedelta(minutes=10)))
    await sync(real_db, fake, at, clock)
    clock.advance(timedelta(minutes=10))
    synced = await sync(real_db, fake, at, clock)
    assert synced.outcome == "synced"
    row = await account_of(real_db, at.account_id)
    assert row.not_before is None
    clock.advance(timedelta(minutes=1))
    await make(real_db, at, "Hier")
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()


async def test_a_change_after_the_wait_but_before_the_round_is_due_at_the_wait(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Throttled, then a change: due exactly when the provider said."""
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    fake.fail("changes", Throttled(timedelta(minutes=30)))
    await sync(real_db, fake, at, clock)
    clock.advance(timedelta(minutes=29))
    await make(real_db, at, "Hier")
    assert (await account_of(real_db, at.account_id)).next_sync_at == T0 + timedelta(minutes=30)
