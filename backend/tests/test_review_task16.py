"""Review of M10 task 16 (mirror copies): proofs of the findings R16-1..5. Each test
states what decision 15 asks and fails on the branch as reviewed (b46897a)."""

from datetime import UTC, datetime

import pytest

from app.core.errors import Conflict
from app.modules.calendars.models import Calendar
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sync import push
from app.modules.calendars.sync.copy_target import set_copy_target
from app.modules.calendars.sync.engine import Outcome
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    LinkMode,
)
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_calendar_sync import change, clock, delete, drain, masters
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
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def _invited(real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock):  # type: ignore[no-untyped-def]
    """Olga's event in a local calendar of hers, Anna invited, Anna's copy at Google."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@x.com")
    calendar_id = await local_calendar(real_db, organiser)
    event_id = await make_event(real_db, calendar_id, organiser, "Runde", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, stub, at, clock)
    rid = copy_id(at.account_id, event_id, 0)
    assert rid in masters_in(stub, at.remote)
    return organiser, anna, at, calendar_id, event_id, rid


async def test_r16_1_an_event_deleted_at_the_organisers_provider_takes_its_copies_along(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Olga's event lives in her two-way linked Google calendar; Anna holds a copy.
    Olga deletes it at Google: the pull removes it outright here, the copy's event
    link cascades, and nothing ever deletes Anna's remote copy (an orphan)."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(
        real_db, google_egress, oauth_stub, clock, organiser, "olga@x.com", target=False
    )
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, organiser, "In Google", SINGLE)
    await invite(real_db, event_id, [anna])
    rid = copy_id(at.account_id, event_id, 0)
    await synced(real_db, google_egress, olga, clock)
    await synced(real_db, google_egress, at, clock)
    assert rid in masters_in(google_egress, at.remote)
    google_egress.state.remove(olga.remote, CalendarEventLink.remote_id_for(event_id, 0))
    await synced(real_db, google_egress, olga, clock)
    await drain(real_db)
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    assert masters_in(google_egress, at.remote) == {}  # the event is gone: so is her copy


async def test_r16_2_our_own_deletion_of_a_copy_read_back_never_declines(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Anna lets her copy target go: the push deletes her copies at Google. The worker
    is lost between the send and its commit (plan, review focus 3): the next round
    reads our own deletion back and takes it as Anna's decline."""
    _, anna, at, _, event_id, _ = await _invited(real_db, google_egress, oauth_stub, clock)
    before = await response_of(real_db, event_id, anna)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        await set_copy_target(
            session,
            await person(session, anna),
            at.account_id,
            None,
            version=account.version,
            clock=clock,
        )

    async def lost(*_: object) -> None:
        raise RuntimeError("worker lost")

    with monkeypatch.context() as patched:
        patched.setattr(push, "_settled", lost)
        try:
            await synced(real_db, google_egress, at, clock)
        except RuntimeError:
            pass
    assert masters_in(google_egress, at.remote) == {}  # the deletion was sent
    await synced(real_db, google_egress, at, clock)
    assert await response_of(real_db, event_id, anna) == before  # she never declined


async def test_r16_3_archiving_the_events_calendar_takes_the_copies_back(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """An archived calendar is gone for everyone (404), its events too: the copies of
    them stay at the provider, nothing marks them."""
    organiser, _, at, calendar_id, _, _ = await _invited(real_db, google_egress, oauth_stub, clock)
    async with real_db.database.session_factory() as session, session.begin():
        calendar = await session.get(Calendar, calendar_id)
        assert calendar is not None
        await CalendarService(session).archive(
            await person(session, organiser), calendar_id, calendar.version
        )
    await drain(real_db)
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    assert masters_in(google_egress, at.remote) == {}


async def test_r16_4_deleting_a_stale_copy_never_fails_the_account(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """The copy of an event whose calendar was archived (R16-3 leaves it) is deleted by
    Anna at Google: the decline raises 404 `event.not_found` inside the page, the page
    fails and its token never moves: every later round fails at the same item."""
    organiser, _, at, calendar_id, _, rid = await _invited(
        real_db, google_egress, oauth_stub, clock
    )
    async with real_db.database.session_factory() as session, session.begin():
        calendar = await session.get(Calendar, calendar_id)
        assert calendar is not None
        await CalendarService(session).archive(
            await person(session, organiser), calendar_id, calendar.version
        )
    await drain(real_db)
    google_egress.state.remove(at.remote, rid)
    outcomes = [(await synced(real_db, google_egress, at, clock)).outcome for _ in range(3)]
    assert outcomes == [Outcome.SYNCED] * 3


async def test_r16_5_a_target_that_leaves_two_way_keeps_no_stale_copies(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Decision 15: the state here wins. Once the target link is read-only its copies
    are neither deleted nor ever written again: the event moves here, Anna's Google
    calendar goes on showing it at its old time, for good.

    Fix wave (rulings-16, R16-5 option a): the target keeps `two_way` (409
    `calendar_sync.copy_target_mode`); choosing no target first withdraws the copies
    while the link still writes, and then the mode may change."""
    _, anna, at, _, event_id, rid = await _invited(real_db, google_egress, oauth_stub, clock)
    async with real_db.database.session_factory() as session:
        link = await session.get(CalendarLink, at.link_id)
        assert link is not None
        links = LinkService(session, between=session.commit, clock=clock)
        actor = await person(session, anna)
        with pytest.raises(Conflict) as refused:
            await links.set_mode(actor, at.link_id, LinkMode.READ_ONLY, link.version)
        assert refused.value.code == "calendar_sync.copy_target_mode"
        await session.rollback()
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        await set_copy_target(
            session, actor, at.account_id, None, version=account.version, clock=clock
        )
        await session.commit()
        link = await session.get(CalendarLink, at.link_id)
        assert link is not None
        await links.set_mode(actor, at.link_id, LinkMode.READ_ONLY, link.version)
        await session.commit()
    await change(
        real_db,
        event_id,
        starts_at=datetime(2026, 11, 26, 13, 0, tzinfo=UTC),
        ends_at=datetime(2026, 11, 26, 14, 0, tzinfo=UTC),
    )
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    held = masters_in(google_egress, at.remote).get(rid)
    assert held is None or "2026-11-26" in str(held["start"])  # gone, or as it is here
    assert held is None  # withdrawn by the next round


async def test_r16_7_a_remote_event_linked_by_its_uid_comes_back_when_its_event_goes(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """One Google event shows in two of Anna's linked calendars (her own and a shared
    one: the same iCalUID). The second read links it to the first's event instead of
    making it (`linking.match`). When the first goes (deleted in that calendar alone),
    the event link cascades and the second calendar's object, still there, is no event
    here: the mirror lacks it until it changes remotely or everything is read anew."""
    anna = await user_id(real_db, real_db.member_email)
    own = await google_for(
        real_db, google_egress, oauth_stub, clock, anna, "anna@x.com", target=False
    )
    shared = await google_for(
        real_db, google_egress, oauth_stub, clock, anna, "team@x.com", target=False
    )
    for cal, rid in ((own.remote, "inmine"), (shared.remote, "inteam")):
        google_egress.state.add(
            cal,
            {
                "id": rid,
                "iCalUID": "one-meeting@google.com",
                "summary": "Teamrunde",
                "start": {"dateTime": "2026-11-25T14:00:00+01:00"},
                "end": {"dateTime": "2026-11-25T15:00:00+01:00"},
            },
        )
    await synced(real_db, google_egress, own, clock)
    await synced(real_db, google_egress, shared, clock)
    google_egress.state.remove(own.remote, "inmine")
    await synced(real_db, google_egress, own, clock)
    await drain(real_db)
    for _ in range(2):
        await synced(real_db, google_egress, shared, clock)
    assert "inteam" in masters_in(google_egress, shared.remote)  # still there at Google
    assert [e.title for e in await masters(real_db, shared.calendar_id)] == ["Teamrunde"]


async def test_r16_1b_an_event_deleted_here_takes_its_copies_along_whoever_syncs_first(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """The same orphan by the ordinary way: Olga deletes her event here. Her account's
    round sends the deletion and purges the tombstone outright (`push._settled`), which
    cascades Anna's copy link before Anna's round deleted her copy."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(
        real_db, google_egress, oauth_stub, clock, organiser, "olga@x.com", target=False
    )
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, organiser, "In Google", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, olga, clock)
    await synced(real_db, google_egress, at, clock)
    await delete(real_db, event_id)
    await drain(real_db)
    await synced(real_db, google_egress, olga, clock)  # Olga's account happens to be first
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    assert masters_in(google_egress, at.remote) == {}
