"""An invitee's copy deleted at her provider is her decline (plan M10 task 16, I17),
judged with care (review R16-2, R16-4): only while the copy is still due at this
link, the decline in a savepoint of its own; a refusal is counted and the copy's link
goes, a concurrent write leaves the item to be read again next round. The account
never fails for it."""

import pytest

from app.core.errors import Conflict, Forbidden
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync import copies
from app.modules.calendars.sync.engine import Outcome
from app.modules.calendars.sync.models import CalendarEventLink
from tests.factories_calendar_sync import clock, event_links, link_of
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


async def _deleted_there(real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock):  # type: ignore[no-untyped-def]
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, stub, at, clock)
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    assert rid in masters_in(stub, at.remote)
    stub.state.remove(at.remote, rid)  # Anna deletes her copy at Google
    return anna, at, event_id


async def test_a_refused_decline_is_counted_and_the_copy_link_goes(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    anna, at, event_id = await _deleted_there(real_db, google_egress, oauth_stub, clock)

    async def refused(*_: object, **__: object) -> None:
        raise Forbidden(code="event.not_invited")

    monkeypatch.setattr(InvitationService, "respond", refused)
    result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[copies.DECLINE_REFUSED]) == (Outcome.SYNCED, 1)
    assert await response_of(real_db, event_id, anna) == Response.NEEDS_ACTION
    # its link went; still invited, the next push made the copy anew
    assert [held.generation for held in await event_links(real_db, at.link_id)] == [1]


async def test_a_decline_meeting_a_concurrent_write_is_read_again_next_round(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    anna, at, event_id = await _deleted_there(real_db, google_egress, oauth_stub, clock)

    async def raced(*_: object, **__: object) -> None:
        raise Conflict(code="event.version_conflict")

    with monkeypatch.context() as patched:
        patched.setattr(InvitationService, "respond", raced)
        result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[copies.DECLINE_LATER]) == (Outcome.SYNCED, 1)
    assert len(await event_links(real_db, at.link_id)) == 1  # the item stays
    assert (await link_of(real_db, at.link_id)).sync_token is None  # read whole next
    result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[copies.DECLINED]) == (Outcome.SYNCED, 1)
    assert await response_of(real_db, event_id, anna) == Response.DECLINED
    assert await event_links(real_db, at.link_id) == []


async def test_a_copy_no_longer_due_deleted_there_declines_nothing(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    anna, at, event_id = await _deleted_there(real_db, google_egress, oauth_stub, clock)

    async def not_due(*_: object, **__: object) -> None:
        return None

    with monkeypatch.context() as patched:
        patched.setattr(copies, "copy_rows", not_due)
        result = await synced(real_db, google_egress, at, clock)
    assert (result.outcome, result.counts[copies.DECLINED]) == (Outcome.SYNCED, 0)
    assert await response_of(real_db, event_id, anna) == Response.NEEDS_ACTION
