"""The Google provider against the stub, writing (plan M10 task 14): our own id and a
lost worker, a deleted id, overrides on their instances, `If-Match`, her answer on an
event organised elsewhere, the attendees that go out (decision 15)."""

import uuid
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.ical.drafts import (
    Content,
    EventDraft,
    OverrideDraft,
    Response,
    Status,
)
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.recurrence import Series
from app.modules.calendars.sync.canonical import draft_hash
from app.modules.calendars.sync.engine import Result, sync_account
from app.modules.calendars.sync.google.mapping import Group, group_etag
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.provider import OutItem, PreconditionFailed, RemoteIdGone
from app.modules.users.models import User
from tests.factories_calendar_sync import clock, drain, event_links, make
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    access_for,
    google_egress,
    google_linked,
    google_stub,
    oauth_stub,
    provider_for,
    state_of,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

ZONE = "Europe/Berlin"
RID = "0f1e2d3c4b5a69788796a5b4c3d2e1f00"


def single(title: str = "Termin", **content: object) -> EventDraft:
    series = Series(datetime(2026, 12, 3, 10), timedelta(hours=1), ZONE, False)
    return EventDraft("uid-1@herd", series, Content(title=title, **content))  # type: ignore[arg-type]


def weekly_with_a_moved_occurrence() -> EventDraft:
    weekly = Series(datetime(2026, 11, 30, 9), timedelta(minutes=30), ZONE, False, "FREQ=WEEKLY")
    moved = OverrideDraft(
        datetime(2026, 12, 7, 9),
        Series(datetime(2026, 12, 7, 11), timedelta(hours=1), ZONE, False),
        Content(title="Verschoben", status=Status.TENTATIVE),
    )
    return EventDraft("uid-2@herd", weekly, Content(title="Jour fixe"), overrides=(moved,))


async def sync_with(real_db: RealDb, provider: object, at: object, clock: SettableClock) -> Result:
    return await sync_account(real_db.database, at.account_id, provider, clock)  # type: ignore[attr-defined, arg-type]


def held(stub: GoogleStub, event_id: str) -> dict[str, object]:
    return stub.state.calendars[CAL].events[event_id]


async def test_a_lost_worker_never_creates_twice(google_egress: GoogleStub) -> None:
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    first = await provider.put(access, state_of(), OutItem(RID, single()), etag=None)
    again = await provider.put(access, state_of(), OutItem(RID, single("Neu")), etag=None)
    assert list(google_egress.state.calendars[CAL].events) == [RID]
    assert held(google_egress, RID)["summary"] == "Neu"
    assert [r.method for r in google_egress.state.log] == ["POST", "POST", "GET", "PATCH"]
    assert first.etag != again.etag
    assert again.etag == group_etag(Group(held(google_egress, RID)))
    sent = google_egress.state.requests("POST")[0].body
    assert sent is not None and sent["id"] == RID and "iCalUID" not in sent


async def test_a_409_on_a_cancelled_remote_event_raises_the_generation_and_inserts_anew(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Hier")
    taken = f"{event_id.hex}0"
    google_egress.state.add(CAL, {"id": taken, "status": "cancelled"})
    with pytest.raises(RemoteIdGone):
        await provider.put(
            access_for(google_egress), state_of(), OutItem(taken, single()), etag=None
        )
    assert (await sync_with(real_db, provider, at, clock)).counts["pushed"] == 1
    (known,) = await event_links(real_db, at.link_id)
    assert (known.generation, known.remote_id) == (1, f"{event_id.hex}1")
    assert held(google_egress, f"{event_id.hex}1")["summary"] == "Hier"
    assert held(google_egress, taken)["status"] == "cancelled"


async def test_an_override_is_written_to_its_instance(google_egress: GoogleStub) -> None:
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    draft = weekly_with_a_moved_occurrence()
    stored = await provider.put(access, state_of(), OutItem(RID, draft), etag=None)
    instance = f"{RID}_20261207T080000Z"  # 09:00 in Berlin
    (patched,) = google_egress.state.requests("PATCH")
    assert patched.path.endswith(f"/events/{instance}")
    assert held(google_egress, instance)["recurringEventId"] == RID
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.etag == stored.etag and item.draft is not None
    assert draft_hash(item.draft) == draft_hash(draft)

    unchanged = replace(draft, overrides=())  # the override dropped: back to the series
    again = await provider.put(access, state_of(), OutItem(RID, unchanged), etag=stored.etag)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.etag == again.etag and item.draft is not None
    assert draft_hash(item.draft) == draft_hash(unchanged)

    gone = replace(unchanged, series=replace(unchanged.series, exdates=(datetime(2026, 12, 7, 9),)))
    await provider.put(access, state_of(), OutItem(RID, gone), etag=again.etag)
    assert held(google_egress, instance)["status"] == "cancelled"
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.draft is not None and draft_hash(item.draft) == draft_hash(gone)


async def test_if_match_failure_becomes_a_conflict(google_egress: GoogleStub) -> None:
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    stored = await provider.put(access, state_of(), OutItem(RID, single()), etag=None)
    google_egress.state.edit(CAL, RID, summary="Dort geändert")
    with pytest.raises(PreconditionFailed):
        await provider.put(access, state_of(), OutItem(RID, single("Hier")), etag=stored.etag)
    assert google_egress.state.requests("PATCH") == []
    fresh = (await provider.changes(access, state_of(), None)).items[0].etag
    google_egress.state.fail(412, "conditionNotMet", method="PATCH")  # changed meanwhile
    with pytest.raises(PreconditionFailed):
        await provider.put(access, state_of(), OutItem(RID, single("Hier")), etag=fresh)
    with pytest.raises(PreconditionFailed):
        await provider.delete(access, state_of(), RID, etag=stored.etag)
    before = held(google_egress, RID)["etag"]
    await provider.delete(access, state_of(), RID, etag=fresh)
    (deleted,) = google_egress.state.requests("DELETE")
    assert (deleted.headers["if-match"], deleted.query["sendUpdates"]) == (before, "all")
    assert held(google_egress, RID)["status"] == "cancelled"
    await provider.delete(access, state_of(), RID, etag=fresh)  # gone already: no failure


async def test_my_response_changes_the_attendee_status_remotely(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL)
    others = [
        {"email": "chef@example.org", "organizer": True, "responseStatus": "accepted"},
        {"email": "gast@example.org", "responseStatus": "declined"},
    ]
    mine = {"email": CAL, "self": True, "responseStatus": "needsAction"}
    state.add(
        CAL,
        {
            "id": "fremd0001",
            "summary": "Fremd",
            "organizer": {"email": "chef@example.org"},
            "attendees": [others[0], mine, others[1]],
            "start": {"dateTime": "2026-12-03T10:00:00+01:00", "timeZone": ZONE},
            "end": {"dateTime": "2026-12-03T11:00:00+01:00", "timeZone": ZONE},
        },
    )
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.draft is not None
    answered = replace(item.draft.content, own=Response.ACCEPTED, title="Hier umbenannt")
    out = OutItem("fremd0001", replace(item.draft, content=answered), organiser_is_self=False)
    stored = await provider.put(access, state_of(), out, etag=item.etag)
    (patched,) = state.requests("PATCH")
    assert patched.body is not None and set(patched.body) == {"attendees"}
    assert patched.query["sendUpdates"] == "all"
    assert held(google_egress, "fremd0001")["attendees"] == [
        others[0],
        mine | {"responseStatus": "accepted"},
        others[1],
    ]
    assert held(google_egress, "fremd0001")["summary"] == "Fremd"
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.etag == stored.etag


async def test_external_attendees_go_out_with_send_updates_and_internal_people_never(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    event_id = await make(real_db, at, "Mit Gästen")
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        actor = await person(session, at.user_id)
        await InvitationService(session).set_attendees(
            actor,
            event_id,
            [Invitee(Kind.USER, id=owner.id), Invitee(Kind.EMAIL, email="gast@example.org")],
            version=1,
        )
    await drain(real_db)
    assert (await sync_with(real_db, provider_for(google_egress), at, clock)).counts["pushed"]
    (sent,) = google_egress.state.requests("POST")
    assert sent.query["sendUpdates"] == "all"
    assert sent.body is not None
    assert sent.body["attendees"] == [
        {"email": "gast@example.org", "responseStatus": "needsAction"}
    ]
    assert real_db.owner_email not in str(sent.body)
    assert uuid.UUID(sent.body["id"][:32]) == event_id


async def test_an_override_google_has_no_instance_for_is_left_and_a_single_sends_none(
    google_egress: GoogleStub,
) -> None:
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    draft = weekly_with_a_moved_occurrence()
    google_egress.state.fail(404, "notFound", method="PATCH")  # no such instance there
    stored = await provider.put(access, state_of(), OutItem(RID, draft), etag=None)
    assert stored.etag is not None
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.etag == stored.etag
    with_instance = await provider.put(access, state_of(), OutItem(RID, draft), etag=stored.etag)
    plain = replace(draft, series=replace(draft.series, rrule=None), overrides=())
    before = len(google_egress.state.requests("PATCH"))
    again = await provider.put(access, state_of(), OutItem(RID, plain), etag=with_instance.etag)
    (patched,) = google_egress.state.requests("PATCH")[before:]  # the master alone
    assert patched.path.endswith(f"/events/{RID}") and patched.body is not None
    assert patched.body["recurrence"] == []
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.etag == again.etag and item.draft is not None
    assert draft_hash(item.draft) == draft_hash(plain)
