"""Review of M10 task 14 (Google Kalender): findings R14-1 to R14-7, each a failing
test. Nothing here fixes code."""

from dataclasses import replace
from datetime import timedelta

import pytest
from pydantic import SecretStr

from app.core.config import get_settings
from app.modules.ai.secret_rotation import rotate_secrets
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.sync.engine import Result, sync_account
from app.modules.calendars.sync.google import client as google_client
from app.modules.calendars.sync.provider import OutItem
from tests.factories_calendar_sync import (
    account_of,
    change,
    clock,
    conflicts,
    linked,
    make,
    masters,
    rows_in,
    sync,
)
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
from tests.support.google_calendar_state import error
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub
from tests.test_calendar_sync_identity import NamedProvider
from tests.test_google_provider_writes import RID, weekly_with_a_moved_occurrence

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

ZONE = "Europe/Berlin"
TIMES = {
    "start": {"dateTime": "2026-12-03T10:00:00+01:00", "timeZone": ZONE},
    "end": {"dateTime": "2026-12-03T11:00:00+01:00", "timeZone": ZONE},
}


async def sync_with(real_db: RealDb, provider: object, at: object, clock: SettableClock) -> Result:
    return await sync_account(real_db.database, at.account_id, provider, clock)  # type: ignore[attr-defined, arg-type]


async def test_r14_1_a_put_broken_off_part_way_makes_no_conflict_of_our_own_write(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
) -> None:
    """A series' put is several requests (the master, then each instance). When one
    of the later ones fails (429, 5xx, a timeout), Google holds a group our own write
    changed; the stored ETag no longer matches, so the next round's put is
    `PreconditionFailed`, the full read finds "both changed" and the person's change
    here is lost to a conflict nobody but us caused (decision 14: no silent loss)."""
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Jour fixe", rrule="FREQ=WEEKLY")
    assert (await sync_with(real_db, provider, at, clock)).counts["pushed"] == 1

    await change(real_db, event_id, title="Jour fixe neu")
    await change(
        real_db, event_id, scope=Scope.THIS, occurrence="2026-12-01T10:00:00", title="Nur dieser"
    )
    state = google_egress.state
    plain, failed = state.patch, []

    def once(cal_id: str, an_id: str, body: dict, if_match: str | None):  # type: ignore[no-untyped-def, type-arg]
        if "_" in an_id and not failed:
            failed.append(an_id)
            return error(429, "rateLimitExceeded")
        return plain(cal_id, an_id, body, if_match)

    state.patch = once  # type: ignore[method-assign]
    try:
        first = await sync_with(real_db, provider, at, clock)
        assert failed and first.outcome == "throttled"
        for _ in range(3):
            clock.advance(timedelta(minutes=10))
            await sync_with(real_db, provider, at, clock)
    finally:
        state.patch = plain  # type: ignore[method-assign]
    assert await conflicts(real_db) == []
    titles = sorted(r.title for r in await rows_in(real_db, at.calendar_id) if not r.deleted_at)
    assert titles == ["Jour fixe neu", "Nur dieser"]
    held = state.calendars[CAL].events
    assert sorted(e["summary"] for e in held.values()) == ["Jour fixe neu", "Nur dieser"]


async def test_r14_2_an_event_cancelled_here_stays_here(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """A cancelled event is sent as a deletion (Google shows no cancelled event). The
    next read then meets Google's tombstone and takes it as a remote deletion: the
    event cancelled here (still shown, its people told "abgesagt") is deleted outright,
    and taking place again later is no longer possible."""
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Abgesagt")
    await sync_with(real_db, provider, at, clock)
    await change(real_db, event_id, status="cancelled")
    for _ in range(3):
        await sync_with(real_db, provider, at, clock)
        clock.advance(timedelta(minutes=10))
    assert [(e.id, e.status) for e in await masters(real_db, at.calendar_id)] == [
        (event_id, "cancelled")
    ]


async def test_r14_3_a_push_does_not_take_away_attendees_the_read_left_out(
    google_egress: GoogleStub,
) -> None:
    """The read keeps at most 100 attendees (and none without a readable address); a
    later change here sends the list it kept, so Google drops the others, and with
    `sendUpdates=all` tells them the event is cancelled for them."""
    state = google_egress.state
    state.calendar(CAL)
    guests = [
        {"email": f"gast{n:03d}@example.org", "responseStatus": "accepted"} for n in range(120)
    ]
    state.add(CAL, {"id": "vielegaeste1", "summary": "Gross", "attendees": guests, **TIMES})
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.draft is not None
    renamed = replace(item.draft, content=replace(item.draft.content, location="Raum 2"))
    await provider.put(access, state_of(), OutItem("vielegaeste1", renamed), etag=item.etag)
    assert len(state.calendars[CAL].events["vielegaeste1"]["attendees"]) == 120


async def test_r14_3_a_push_does_not_cut_texts_the_read_cut(google_egress: GoogleStub) -> None:
    """Google takes titles up to 1,024 characters, we keep 300 (`MAX_TITLE`): the read
    cuts, and any later change here writes the cut title back."""
    state = google_egress.state
    state.calendar(CAL)
    long = "T" * 400
    state.add(CAL, {"id": "langertitel1", "summary": long, **TIMES})
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.draft is not None
    moved = replace(item.draft, content=replace(item.draft.content, location="Raum 2"))
    await provider.put(access, state_of(), OutItem("langertitel1", moved), etag=item.etag)
    assert state.calendars[CAL].events["langertitel1"]["summary"] == long


async def test_r14_4_the_self_attendee_of_another_persons_calendar_is_not_her_answer(
    google_egress: GoogleStub,
) -> None:
    """`attendees[].self` names the calendar the copy lies on, not the account. In a
    calendar a colleague shared with her (his primary, she writes it), `self` is the
    colleague: his answer must not become her attendee row, and her answer here must
    not be written as his."""
    state = google_egress.state
    state.calendar("bob@example.com", "Bob")  # the account is anna@example.com
    assert state.subject == CAL
    state.add(
        "bob@example.com",
        {
            "id": "bobstermin01",
            "summary": "Bobs Einladung",
            "organizer": {"email": "chef@example.org"},
            "attendees": [
                {"email": "chef@example.org", "organizer": True, "responseStatus": "accepted"},
                {"email": "bob@example.com", "self": True, "responseStatus": "declined"},
            ],
            **TIMES,
        },
    )
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of("bob@example.com"), None)).items
    assert item.draft is not None
    assert item.draft.content.own is None


def test_r14_5_a_huge_retry_after_is_the_longest_wait() -> None:
    """`Retry-After: 99999999999999999999` raises `OverflowError` out of the client
    (only `ValueError` is caught): no `Throttled`, an unexpected error in the round."""
    assert google_client._wait("9" * 20) == google_client.LONGEST


async def test_r14_6_an_exception_written_back_is_not_sent_again_with_every_put(
    google_egress: GoogleStub,
) -> None:
    """Google keeps an exception for ever. Once an override was dropped here (written
    back to its plain occurrence), every later put of the series patches that
    exception again (`sendUpdates=all`), one request per occurrence ever changed."""
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    draft = weekly_with_a_moved_occurrence()
    stored = await provider.put(access, state_of(), OutItem(RID, draft), etag=None)
    plain = replace(draft, overrides=())
    stored = await provider.put(access, state_of(), OutItem(RID, plain), etag=stored.etag)
    fresh = (await provider.changes(access, state_of(), None)).items[0].etag
    before = len(google_egress.state.requests("PATCH"))
    renamed = replace(plain, content=replace(plain.content, busy=False))
    stored = await provider.put(access, state_of(), OutItem(RID, renamed), etag=fresh)
    again = len(google_egress.state.requests("PATCH"))
    assert again - before <= 2  # the master, and the exception that follows it
    await provider.put(access, state_of(), OutItem(RID, renamed), etag=stored.etag)
    assert len(google_egress.state.requests("PATCH")) - again == 1  # nothing changed


async def test_r14_7_busy_changed_here_on_an_event_organised_elsewhere_reaches_her_copy(
    google_egress: GoogleStub,
) -> None:
    """I12 lets her change `busy` on an event organised elsewhere. `busy` is in the
    hash, so the change is "sent": but only her answer goes, the link is `synced`
    with `busy` as here, and the organiser's next change brings Google's `opaque`
    back over it without a conflict."""
    state = google_egress.state
    state.calendar(CAL)
    state.add(
        CAL,
        {
            "id": "fremd0002",
            "summary": "Fremd",
            "organizer": {"email": "chef@example.org"},
            "attendees": [
                {"email": "chef@example.org", "organizer": True, "responseStatus": "accepted"},
                {"email": CAL, "self": True, "responseStatus": "accepted"},
            ],
            **TIMES,
        },
    )
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert item.draft is not None
    free = replace(item.draft, content=replace(item.draft.content, busy=False))
    out = OutItem("fremd0002", free, organiser_is_self=False)
    await provider.put(access, state_of(), out, etag=item.etag)
    assert state.calendars[CAL].events["fremd0002"].get("transparency") == "transparent"


async def test_r14_8_a_key_rotation_keeps_the_account_the_same(
    real_db: RealDb, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`scripts/rotate_secrets.py` says the old key can go once it ran. The identity
    digest is rewritten only by a round that still has the old key: an account that
    did not sync in between (paused, failing, waiting for her consent, or simply not
    due yet) is "another account" for good, whatever she consents to."""
    old, new = SecretStr("o" * 48), SecretStr("n" * 48)
    settings = get_settings()
    monkeypatch.setattr(settings, "secret_key", old)
    monkeypatch.setattr(settings, "secret_key_previous", None)
    named = NamedProvider()
    at = await linked(real_db, named, clock)
    assert (await sync(real_db, named, at, clock)).outcome == "synced"
    monkeypatch.setattr(settings, "secret_key", new)
    monkeypatch.setattr(settings, "secret_key_previous", old)
    async with real_db.database.session_factory() as session, session.begin():
        await rotate_secrets(session)
    monkeypatch.setattr(settings, "secret_key_previous", None)  # as the script allows
    clock.advance(timedelta(minutes=10))
    outcome = (await sync(real_db, named, at, clock)).outcome
    assert (outcome, (await account_of(real_db, at.account_id)).last_code) == ("synced", None)


async def test_r14_9_an_invitation_to_one_occurrence_of_someone_elses_series_is_an_event(
    google_egress: GoogleStub,
) -> None:
    """Invited to a single occurrence of a series, her calendar holds an event with
    `recurringEventId` whose series is not in it (GET: 404). The read takes the
    missing series as a deleted object: the invitation never shows, uncounted, and
    she looks free."""
    state = google_egress.state
    state.calendar(CAL)
    state.add(
        CAL,
        {
            "id": "fremdeserie01_20261203T090000Z",
            "recurringEventId": "fremdeserie01",
            "originalStartTime": {"dateTime": "2026-12-03T10:00:00+01:00", "timeZone": ZONE},
            "summary": "Nur dieses eine Mal",
            "organizer": {"email": "chef@example.org"},
            "attendees": [{"email": CAL, "self": True, "responseStatus": "needsAction"}],
            **TIMES,
        },
    )
    provider, access = provider_for(google_egress), access_for(google_egress)
    items = (await provider.changes(access, state_of(), None)).items
    assert [(i.deleted, i.draft is not None) for i in items] == [(False, True)]


async def test_r14_10_one_event_google_refuses_does_not_stop_the_others(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """A 400 (or 403, 404) for one event's write is `Unavailable`: the round fails,
    every round again at the same event, and nothing after it is ever sent; after
    five rounds the account is `failing`."""
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    await make(real_db, at, "Abgelehnt")
    await make(real_db, at, "Gut")
    state = google_egress.state
    plain = state.insert

    def refusing(cal_id: str, body: dict):  # type: ignore[no-untyped-def, type-arg]
        if body.get("summary") == "Abgelehnt":
            return error(400, "invalid")
        return plain(cal_id, body)

    state.insert = refusing  # type: ignore[method-assign]
    try:
        for _ in range(6):
            await sync_with(real_db, provider, at, clock)
            clock.advance(timedelta(hours=2))
    finally:
        state.insert = plain  # type: ignore[method-assign]
    assert [e["summary"] for e in state.calendars[CAL].events.values()] == ["Gut"]
    assert (await account_of(real_db, at.account_id)).state == "active"
