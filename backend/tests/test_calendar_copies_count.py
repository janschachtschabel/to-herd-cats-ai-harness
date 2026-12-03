"""Mirror copies (plan M10 task 16) are no events of the mirrored calendar: they do not
count toward its link's `MAX_LINK_EVENTS` (review R16-10)."""

import pytest

from app.modules.calendars.sync import models
from app.modules.calendars.sync.models import CalendarLink, LinkStatus
from tests.factories_calendar_sync import clock, masters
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


async def test_copies_never_count_toward_the_targets_events(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    calendar_id = await local_calendar(real_db, organiser)
    for title in ("Eins", "Zwei"):
        event_id = await make_event(real_db, calendar_id, organiser, title, SINGLE)
        await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    assert len(masters_in(google_egress, at.remote)) == 2
    monkeypatch.setattr(models, "MAX_LINK_EVENTS", 1)
    google_egress.state.add(
        at.remote,
        {
            "id": "hers",
            "summary": "Ihr eigener",
            "start": {"dateTime": "2026-11-26T14:00:00+01:00"},
            "end": {"dateTime": "2026-11-26T15:00:00+01:00"},
        },
    )
    await synced(real_db, google_egress, at, clock)
    async with real_db.database.session_factory() as session:
        link = await session.get(CalendarLink, at.link_id)
        assert link is not None and link.state == LinkStatus.OK
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Ihr eigener"]
