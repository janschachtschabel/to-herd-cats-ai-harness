"""A kept remote deletion the provider refuses, or cannot take now (plan M10 task 16,
re-check RC16-3): refused for its object (403, 405, 423 or `Refused`) its row goes,
counted; a transient failure leaves it for the next round. Neither fails the round
or keeps the links from being read."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.modules.calendars.sync import remote_deletions
from app.modules.calendars.sync.engine import Outcome
from app.modules.calendars.sync.provider import Refused, Throttled, Unavailable
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from tests.factories_calendar_sync import (
    Linked,
    account_of,
    clock,
    draft,
    fake,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def _kept(real_db: RealDb, at: Linked) -> list[CalendarRemoteDeletion]:
    async with real_db.database.session_factory() as session:
        return list(
            (
                await session.scalars(
                    select(CalendarRemoteDeletion).where(
                        CalendarRemoteDeletion.account_id == at.account_id
                    )
                )
            ).all()
        )


async def _keep_one(real_db: RealDb, at: Linked) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        session.add(
            CalendarRemoteDeletion(
                org_id=at.org_id,
                account_id=at.account_id,
                calendar_remote_id=at.remote,
                remote_id="a-copy",
                etag='"7"',
            )
        )


@pytest.mark.parametrize(
    "refusal",
    [
        Unavailable("calendar_sync.http_403"),
        Unavailable("calendar_sync.http_405"),
        Unavailable("calendar_sync.http_423"),
        Refused("calendar_sync.http_400"),
    ],
)
async def test_a_refused_deletion_goes_counted_and_the_round_reads_on(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, refusal: Exception
) -> None:
    at = await linked(real_db, fake, clock)
    await _keep_one(real_db, at)
    fake.add(at.remote, draft("Dort"))
    fake.fail("delete", refusal)
    result = await sync(real_db, fake, at, clock)
    assert (result.outcome, result.counts[remote_deletions.REFUSED]) == (Outcome.SYNCED, 1)
    assert await _kept(real_db, at) == []
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort"]


@pytest.mark.parametrize(
    "failure",
    [
        Unavailable("calendar_sync.http_500"),
        Unavailable("calendar_sync.timeout"),
        Throttled(timedelta(minutes=5)),
    ],
)
async def test_a_transient_failure_leaves_the_row_and_the_round_reads_on(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock, failure: Exception
) -> None:
    at = await linked(real_db, fake, clock)
    await _keep_one(real_db, at)
    fake.add(at.remote, draft("Dort"))
    fake.fail("delete", failure)
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == Outcome.SYNCED
    assert result.counts[remote_deletions.WAITING] == 1
    assert len(await _kept(real_db, at)) == 1  # for the next round
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort"]
    assert (await account_of(real_db, at.account_id)).next_sync_at > clock.now()  # not hot
    result = await sync(real_db, fake, at, clock)
    assert result.counts[remote_deletions.DELETED] == 1
    assert await _kept(real_db, at) == []
