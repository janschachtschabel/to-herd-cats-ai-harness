"""Re-check of M10 task 16's fix wave (d97b00a): proof of the new finding RC16-1. It
fails on the branch as re-checked."""

import pytest

from app.modules.calendars.sync import accounts
from app.modules.calendars.sync.accounts import AccountService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_calendar_sync import clock
from tests.factories_copies import (
    SINGLE,
    google_for,
    invite,
    local_calendar,
    make_event,
    masters_in,
    response_of,
    synced,
    user_id,
)
from tests.factories_google import (
    _google_stub,
    _oauth_stub,
    google_egress,
    google_stub,
    oauth_stub,
    provider_for,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def test_rc16_1_a_disconnect_that_breaks_off_after_its_deletions_never_declines(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Disconnecting deletes the copies at the provider after `between()` committed,
    with their event links still in place, and only then lets the account go in a
    second transaction. When that second part does not happen (the process stops in
    the up to 60 seconds, or any step after fails), the account stays with copies whose
    remote objects we deleted: its next round reads them as deleted there and declines
    for her (review R16-2 again: the intent is not noted before sending)."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    assert copy_id(at.account_id, event_id, 0) in masters_in(google_egress, at.remote)
    before = await response_of(real_db, event_id, anna)

    async def stopped(*_: object, **__: object) -> None:
        raise RuntimeError("the process stopped")

    providers = {"google": provider_for(google_egress)}
    with monkeypatch.context() as patched:
        patched.setattr(accounts, "release", stopped)
        async with real_db.database.session_factory() as session:
            service = AccountService(session, clock, between=session.commit, providers=providers)
            with pytest.raises(RuntimeError):
                await service.disconnect(
                    await person(session, anna), at.account_id, keep_events=True
                )
            await session.rollback()
    assert masters_in(google_egress, at.remote) == {}  # the deletions were sent
    async with real_db.database.session_factory() as session:
        assert await session.get(CalendarAccount, at.account_id) is not None  # still hers
    await synced(real_db, google_egress, at, clock)
    assert await response_of(real_db, event_id, anna) == before  # she never declined
