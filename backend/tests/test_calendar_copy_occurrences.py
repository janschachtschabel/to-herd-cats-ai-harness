"""One occurrence she alone is invited to is copied as a single event (plan M10 task
16, decision 15, review R16-12): the override as its own copy under its own remote id
and a UID of its own; it follows the override, and goes once it is no longer hers
alone or no longer takes place."""

import uuid

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.events import EventService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarEventLink
from tests.factories_calendar_sync import change, clock, drain, event_links
from tests.factories_copies import (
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

BASE = "https://herd.example.com"
WEEK = "2026-12-01T10:00:00"  # the third occurrence, 09:00 UTC


@pytest.fixture(autouse=True)
def public_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "public_url", BASE)


async def _override(real_db: RealDb, series_id: uuid.UUID) -> CalendarEvent:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(CalendarEvent).where(
                CalendarEvent.series_id == series_id, CalendarEvent.deleted_at.is_(None)
            )
        )
        assert found is not None
        return found


async def _occurrence_copied(
    real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock
):  # type: ignore[no-untyped-def]
    """Olga's weekly series without Anna; Anna invited to its third occurrence alone."""
    olga = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@example.com")
    series_id = await make_event(real_db, await local_calendar(real_db, olga), olga, "Jour fixe")
    await change(real_db, series_id, scope=Scope.THIS, occurrence=WEEK, title="Mit Anna")
    override = await _override(real_db, series_id)
    await invite(real_db, override.id, [anna])
    assert (await synced(real_db, stub, at, clock)).outcome == "synced"
    return anna, at, series_id, override


async def test_an_occurrence_she_alone_is_invited_to_is_copied_as_a_single_event(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, at, series_id, override = await _occurrence_copied(real_db, google_egress, oauth_stub, clock)
    rid = CalendarEventLink.remote_id_for(override.id, 0)
    held = masters_in(google_egress, at.remote)
    assert list(held) == [rid]  # the occurrence alone, never the series
    copy = held[rid]
    assert copy["summary"] == "Mit Anna"
    assert not copy.get("recurrence")
    assert copy["start"]["dateTime"].startswith("2026-12-01T10:00:00")  # type: ignore[index]
    assert copy["description"] == f"{BASE}/calendar?event={override.id}"
    uid = copy["extendedProperties"]["private"]["herdUid"]  # type: ignore[index]
    assert uid != override.uid  # its own UID: never the series' beside another copy
    [link] = await event_links(real_db, at.link_id)
    assert (link.event_id, link.copy, link.copy_ours) == (override.id, True, True)
    assert series_id != override.id


async def test_the_occurrence_copy_follows_the_override(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, at, _, override = await _occurrence_copied(real_db, google_egress, oauth_stub, clock)
    await change(real_db, override.id, title="Verschoben")
    assert (await synced(real_db, google_egress, at, clock)).outcome == "synced"
    rid = CalendarEventLink.remote_id_for(override.id, 0)
    assert masters_in(google_egress, at.remote)[rid]["summary"] == "Verschoben"


async def test_invited_to_the_series_too_the_series_copy_takes_its_place(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    anna, at, series_id, override = await _occurrence_copied(
        real_db, google_egress, oauth_stub, clock
    )
    await invite(real_db, series_id, [anna])
    assert (await synced(real_db, google_egress, at, clock)).outcome == "synced"
    held = masters_in(google_egress, at.remote)
    assert list(held) == [CalendarEventLink.remote_id_for(series_id, 0)]
    [link] = await event_links(real_db, at.link_id)
    assert link.event_id == series_id


async def test_a_deleted_occurrence_takes_its_copy_along(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, at, _, override = await _occurrence_copied(real_db, google_egress, oauth_stub, clock)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(CalendarEvent, override.id)
        assert row is not None
        actor = await person(session, row.organizer_id)
        await EventService(session).delete(
            actor, override.id, scope=Scope.ALL, occurrence=None, version=row.version
        )
    await drain(real_db)
    assert (await synced(real_db, google_egress, at, clock)).outcome == "synced"
    assert masters_in(google_egress, at.remote) == {}
    assert await event_links(real_db, at.link_id) == []
