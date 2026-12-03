"""A copy's remote object outlives its event link only as a remote deletion (plan M10
task 16, review R16-1): kept before the link goes, its account woken, worked off by
the account's next round (`remote_deletions.work_off`)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.calendars.models import Calendar
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sync import remote_deletions, withdrawal
from app.modules.calendars.sync.engine import Outcome
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount, CalendarEventLink
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from app.modules.calendars.sync.remote_ids import copy_id
from app.worker.upkeep import remove_expired
from tests.factories_calendar_sync import account_of, clock, delete, drain, event_links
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
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def _copied(real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock):  # type: ignore[no-untyped-def]
    """Olga's event in her two-way linked Google calendar, Anna's copy at Google, and
    Olga's deletion there read by her round: Anna's copy is kept to delete."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(real_db, stub, oauth, clock, organiser, "olga@x.com", target=False)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, organiser, "In Google", SINGLE)
    await invite(real_db, event_id, [anna])
    rid = copy_id(at.account_id, event_id, 0)
    await synced(real_db, stub, olga, clock)
    await synced(real_db, stub, at, clock)
    assert rid in masters_in(stub, at.remote)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.next_sync_at = clock.now() + timedelta(hours=1)
    stub.state.remove(olga.remote, CalendarEventLink.remote_id_for(event_id, 0))
    await synced(real_db, stub, olga, clock)
    return at, rid


async def _kept(real_db: RealDb) -> list[CalendarRemoteDeletion]:
    async with real_db.database.session_factory() as session:
        return list((await session.scalars(select(CalendarRemoteDeletion))).all())


async def test_a_kept_deletion_wakes_its_account_and_its_round_sends_it(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(withdrawal, "CLOCK", clock)
    at, rid = await _copied(real_db, google_egress, oauth_stub, clock)
    (kept,) = await _kept(real_db)
    assert (kept.account_id, kept.calendar_remote_id, kept.remote_id) == (
        at.account_id,
        at.remote,
        rid,
    )
    assert kept.etag is not None  # sent `If-Match` its last ETag
    await drain(real_db)
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()
    result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[remote_deletions.DELETED]) == (Outcome.SYNCED, 1)
    assert masters_in(google_egress, at.remote) == {}
    assert await _kept(real_db) == []
    (deleted,) = google_egress.state.requests("DELETE")
    assert deleted.headers.get("if-match")  # the group's ETag compared, then its own sent


async def test_a_refused_deletion_is_given_up_and_a_failing_one_waits(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at, _ = await _copied(real_db, google_egress, oauth_stub, clock)
    google_egress.state.fail(500, method="DELETE")
    result = await synced(real_db, google_egress, at, clock)  # never fails the round (RC16-3)
    assert (result.outcome, result.counts[remote_deletions.WAITING]) == (Outcome.SYNCED, 1)
    assert len(await _kept(real_db)) == 1  # waits for the next round
    google_egress.state.fail(400, method="DELETE")
    result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[remote_deletions.REFUSED]) == (Outcome.SYNCED, 1)
    assert await _kept(real_db) == []


async def test_a_round_takes_at_most_a_batch_and_is_due_again_at_once(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at, _ = await _copied(real_db, google_egress, oauth_stub, clock)
    async with real_db.database.session_factory() as session, session.begin():
        session.add(
            CalendarRemoteDeletion(
                org_id=at.org_id,
                account_id=at.account_id,
                calendar_remote_id=at.remote,
                remote_id="gone-already",
            )
        )
    monkeypatch.setattr(remote_deletions, "BATCH", 1)
    await synced(real_db, google_egress, at, clock)
    assert len(await _kept(real_db)) == 0  # one at the start, one after the links
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()


async def test_archiving_the_events_calendar_withdraws_its_copies_and_wakes_them(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(withdrawal, "CLOCK", clock)
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    calendar_id = await local_calendar(real_db, organiser)
    event_id = await make_event(real_db, calendar_id, organiser, "Runde", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.next_sync_at = clock.now() + timedelta(hours=1)
        calendar = await session.get(Calendar, calendar_id)
        assert calendar is not None
        await CalendarService(session).archive(
            await person(session, organiser), calendar_id, calendar.version
        )
    assert await event_links(real_db, at.link_id) == []
    assert [k.remote_id for k in await _kept(real_db)] == [copy_id(at.account_id, event_id, 0)]
    await drain(real_db)
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()


async def test_a_copy_never_holds_a_tombstone_and_the_upkeep_keeps_it_to_delete(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Review R16-9: an invitee's account that does not sync (paused, failing) holds no
    deleted event past its 30 days; the upkeep keeps the copy's remote object first."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    await delete(real_db, event_id)  # Anna's account does not sync for long
    await drain(real_db)
    later = datetime.now(UTC) + timedelta(days=40)
    async with real_db.database.session_factory() as session, session.begin():
        assert await remove_expired(session, "calendar_event", later, 100) == 1
    assert [k.remote_id for k in await _kept(real_db)] == [copy_id(at.account_id, event_id, 0)]
    assert await event_links(real_db, at.link_id) == []
    await synced(real_db, google_egress, at, clock)
    assert masters_in(google_egress, at.remote) == {}
