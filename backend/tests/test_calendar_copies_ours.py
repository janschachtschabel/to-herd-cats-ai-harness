"""Whose a mirror copy is (plan M10 task 16, review R16-17): stored on its event link
(`copy_ours`), never read from the remote id's form. Two people whose copy targets are
one shared Google calendar: the second meets the first's copy there by its UID and
links it, but it is not hers to write or delete."""

from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.sync.google.mapping import COPY_KEY
from app.modules.calendars.sync.pull_item import FOREIGN_COPY
from app.modules.calendars.sync.remote_ids import ID_TAKEN, copy_id
from tests.factories_calendar_sync import clock, event_links, link_of, masters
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
    rid = copy_id(olga.account_id, event_id, 0)  # Olga's copy, met by Anna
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


async def test_a_linked_remote_event_she_no_longer_takes_part_in_becomes_an_event(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Review R16-7 (b): once she no longer takes part the link goes and its link's
    token is forgotten, so the remote object is read as an event of her calendar."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    await invite(real_db, event_id, [anna])
    async with real_db.database.session_factory() as session:
        uid = (await session.get(CalendarEvent, event_id)).uid  # type: ignore[union-attr]
    google_egress.state.add(
        at.remote,
        {
            "id": "bymail",
            "iCalUID": uid,
            "summary": "Treffen (Mail)",
            "organizer": {"email": "olga@extern.example"},
            "start": {"dateTime": "2026-11-25T14:00:00+01:00"},
            "end": {"dateTime": "2026-11-25T15:00:00+01:00"},
        },
    )
    assert (await synced(real_db, google_egress, at, clock)).counts["linked"] == 1
    await invite(real_db, event_id, [])  # Anna is taken off here
    await synced(real_db, google_egress, at, clock)
    assert (await link_of(real_db, at.link_id)).sync_token is None
    await synced(real_db, google_egress, at, clock)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Treffen (Mail)"]
    assert "bymail" in masters_in(google_egress, at.remote)


async def test_an_event_of_her_linked_calendars_is_never_matched_in_the_target(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Review R16-7 (a): one remote event in her own linked calendar and in her copy
    target (one iCalUID) is an event in each, never a link behind the other."""
    anna = await user_id(real_db, real_db.member_email)
    own = await google_for(
        real_db, google_egress, oauth_stub, clock, anna, "anna@x.com", target=False
    )
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "team@x.com")
    for cal, rid in ((own.remote, "inmine"), (at.remote, "inteam")):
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
    assert (await synced(real_db, google_egress, at, clock)).counts["linked"] == 0
    for calendar_id in (own.calendar_id, at.calendar_id):
        assert [e.title for e in await masters(real_db, calendar_id)] == ["Teamrunde"]


async def test_an_object_of_another_account_under_her_copys_id_is_never_written(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """Review M10b-B-1: an object that holds her copy's id and carries another
    account's mark is no copy of hers. Read, it is not taken in as an event; her copy's
    insert meets it (409) and is refused (`copy_id_taken`), never written over."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    await invite(real_db, event_id, [anna])
    rid = copy_id(at.account_id, event_id, 0)
    google_egress.state.add(
        at.remote,
        {
            "id": rid,
            "summary": "Fremd",
            "start": {"dateTime": "2026-11-25T14:00:00+01:00"},
            "end": {"dateTime": "2026-11-25T15:00:00+01:00"},
            "extendedProperties": {"private": {COPY_KEY: "0" * 32}},
        },
    )
    result = await synced(real_db, google_egress, at, clock)
    assert (result.counts[FOREIGN_COPY], result.counts[ID_TAKEN]) == (1, 1)
    assert masters_in(google_egress, at.remote)[rid]["summary"] == "Fremd"
    assert await masters(real_db, at.calendar_id) == []
