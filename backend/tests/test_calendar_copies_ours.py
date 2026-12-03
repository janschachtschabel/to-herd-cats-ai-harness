"""Whose a mirror copy is (plan M10 task 16, review R16-17): stored on its event link
(`copy_ours`), never read from the remote id's form. Two people whose copy targets are
one shared Google calendar: the second meets the first's copy there by its UID and
links it, but it is not hers to write or delete."""

from app.modules.calendars.attendee_models import Response
from app.modules.calendars.sync.models import CalendarEventLink
from tests.factories_calendar_sync import clock, event_links
from tests.factories_copies import (
    SINGLE,
    answer,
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


async def test_a_copy_met_in_a_shared_target_is_never_written_by_the_second_person(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "team@x.com")
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "team@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    await synced(real_db, google_egress, olga, clock)
    assert rid in masters_in(google_egress, "team@x.com")
    await synced(real_db, google_egress, at, clock)
    (theirs,) = await event_links(real_db, at.link_id)
    assert (theirs.remote_id, theirs.copy, theirs.copy_ours) == (rid, True, False)
    (mine,) = await event_links(real_db, olga.link_id)
    assert (mine.remote_id, mine.copy, mine.copy_ours) == (rid, True, True)
    await answer(real_db, event_id, anna, Response.DECLINED)
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    assert rid in masters_in(google_egress, "team@x.com")  # Olga's copy stays
    (theirs,) = await event_links(real_db, at.link_id)  # linked while she takes part
    assert not theirs.copy_ours
