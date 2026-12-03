"""A copy target unlinked, or its account disconnected (plan M10 task 16, review
R16-5): unlinking keeps the copies' remote objects under the account, so its next
round deletes them though the link is gone; disconnecting deletes them at the provider
first, within the request's limits, and what is left then stays there."""

import asyncio

import pytest
from sqlalchemy import select

from app.modules.calendars.sync import disconnecting, remote_limit
from app.modules.calendars.sync.accounts import AccountService
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.provider import Unavailable
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_calendar_sync import clock
from tests.factories_copies import (
    SINGLE,
    google_for,
    invite,
    local_calendar,
    make_event,
    masters_in,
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


async def _copied(real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock):  # type: ignore[no-untyped-def]
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, stub, at, clock)
    rid = copy_id(at.account_id, event_id, 0)
    assert rid in masters_in(stub, at.remote)
    return anna, at, rid


async def test_unlinking_the_target_leaves_its_copies_to_the_next_round(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    anna, at, rid = await _copied(real_db, google_egress, oauth_stub, clock)
    async with real_db.database.session_factory() as session, session.begin():
        links = LinkService(session, between=session.commit, clock=clock)
        await links.unlink(await person(session, anna), at.link_id, keep_events=True)
    async with real_db.database.session_factory() as session:
        kept = (await session.scalars(select(CalendarRemoteDeletion))).all()
        assert [(k.calendar_remote_id, k.remote_id) for k in kept] == [(at.remote, rid)]
    assert rid in masters_in(google_egress, at.remote)
    await synced(real_db, google_egress, at, clock)  # the account has no link now
    assert masters_in(google_egress, at.remote) == {}


async def test_disconnecting_deletes_the_copies_at_the_provider_first(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    anna, at, _ = await _copied(real_db, google_egress, oauth_stub, clock)
    providers = {"google": provider_for(google_egress)}
    async with real_db.database.session_factory() as session:
        service = AccountService(session, clock, between=session.commit, providers=providers)
        await service.disconnect(await person(session, anna), at.account_id, keep_events=True)
        await session.commit()
    assert masters_in(google_egress, at.remote) == {}
    async with real_db.database.session_factory() as session:
        assert await session.get(CalendarAccount, at.account_id) is None


async def test_disconnecting_past_the_limit_asks_nothing_and_still_disconnects(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    anna, at, rid = await _copied(real_db, google_egress, oauth_stub, clock)
    monkeypatch.setattr(remote_limit, "REMOTE_LIMIT", 0)
    providers = {"google": provider_for(google_egress)}
    google_egress.state.log.clear()
    async with real_db.database.session_factory() as session:
        service = AccountService(session, clock, between=session.commit, providers=providers)
        await service.disconnect(await person(session, anna), at.account_id, keep_events=True)
        await session.commit()
    assert google_egress.state.requests("DELETE") == []
    assert rid in masters_in(google_egress, at.remote)  # stays (docs/KALENDER.md)
    async with real_db.database.session_factory() as session:
        assert await session.get(CalendarAccount, at.account_id) is None


async def test_disconnecting_waits_on_the_access_no_longer_than_the_call_limit(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The access (an OAuth renewal) counts inside the call's limit (re-check RC16-4)."""
    anna, at, rid = await _copied(real_db, google_egress, oauth_stub, clock)

    async def slow(*_: object) -> object:
        await asyncio.sleep(30)
        raise AssertionError("never reached")

    monkeypatch.setattr(disconnecting, "access_of", slow)
    monkeypatch.setattr(disconnecting, "PROVIDER_CALL_SECONDS", 0.2)
    providers = {"google": provider_for(google_egress)}
    async with real_db.database.session_factory() as session:
        service = AccountService(session, clock, between=session.commit, providers=providers)
        async with asyncio.timeout(10):
            await service.disconnect(await person(session, anna), at.account_id, keep_events=True)
        await session.commit()
    assert rid in masters_in(google_egress, at.remote)  # stays (docs/KALENDER.md)
    async with real_db.database.session_factory() as session:
        assert await session.get(CalendarAccount, at.account_id) is None


class _RefusingFirst:
    """The Google provider, whose first DELETE a CalDAV-like 403 refuses."""

    def __init__(self, inner: object) -> None:
        self.inner, self.refused = inner, False

    def __getattr__(self, name: str) -> object:
        return getattr(self.inner, name)

    async def delete(self, *args: object, **kwargs: object) -> None:
        if not self.refused:
            self.refused = True
            raise Unavailable("calendar_sync.http_403")
        await self.inner.delete(*args, **kwargs)  # type: ignore[attr-defined]


async def test_disconnecting_passes_over_a_deletion_refused_for_its_object(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """A copy refused for its object (403, 405, 423) never keeps the next from going
    (re-check RC16-3)."""
    anna, at, first = await _copied(real_db, google_egress, oauth_stub, clock)
    organiser = await user_id(real_db, real_db.owner_email)
    other = await make_event(
        real_db, await local_calendar(real_db, organiser, "Zweiter"), organiser, "Zwei", SINGLE
    )
    await invite(real_db, other, [anna])
    await synced(real_db, google_egress, at, clock)
    second = copy_id(at.account_id, other, 0)
    assert {first, second} <= set(masters_in(google_egress, at.remote))
    providers = {"google": _RefusingFirst(provider_for(google_egress))}
    async with real_db.database.session_factory() as session:
        service = AccountService(session, clock, between=session.commit, providers=providers)  # type: ignore[arg-type]
        await service.disconnect(await person(session, anna), at.account_id, keep_events=True)
        await session.commit()
    assert len(masters_in(google_egress, at.remote)) == 1  # the refused one stays alone
