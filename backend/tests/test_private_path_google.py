"""The private event on the way to Google (plan M10 task 14, review R14-14): what a
round sends to Google, every request's body as the stub logged it, holds only what the
account's person sees in full by the lists' rule (`local.rows_of`). A team calendar is
never mirrored: nothing of it goes; an admin's private event in her own linked calendar
is never sent; an occurrence an admin made private in a series she sees goes as an
EXDATE of the master, never as an instance carrying its content.

The engine opens its own transactions; here they are savepoints on the test's
connection (`test_private_path_sync._Beside`), so it sees the fixture's rows."""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.event_models import EventVisibility
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.models import CalendarSetting
from app.modules.calendars.sync.engine import LINK_REFUSED, Result, sync_account
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkMode,
    Provider,
)
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, actor_of
from tests.factories_calendar_sync import clock
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    google_egress,
    google_stub,
    oauth_stub,
    provider_for,
)
from tests.factories_purposes import calendar_connector
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.test_private_path_sync import _Beside, _mark_all, _own_calendar, written_before_a4

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

WEEKLY = Times(
    starts_at=datetime(2026, 11, 23, 9, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 23, 10, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
    rrule="FREQ=WEEKLY;COUNT=4",
)


async def _google(
    session: AsyncSession,
    stub: GoogleStub,
    user: User,
    calendar_id: uuid.UUID,
    space_id: uuid.UUID,
    now: datetime,
) -> uuid.UUID:
    """Her Google account (the stub's origin) and a two-way link of the calendar to
    `CAL` at the stub."""
    setting = await session.get(CalendarSetting, user.org_id)
    if setting is None:
        session.add(CalendarSetting(org_id=user.org_id, sync_enabled=True))
    else:
        setting.sync_enabled = True
    connector = await calendar_connector(session, user)
    account = CalendarAccount(
        org_id=user.org_id,
        user_id=user.id,
        provider=Provider.GOOGLE,
        connector_id=connector.id,
        origins=[stub.origin],
        next_sync_at=now,
        version=1,
    )
    session.add(account)
    await session.flush()
    session.add(
        CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar_id,
            space_id=space_id,
            remote_id=CAL,
            mode=LinkMode.TWO_WAY,
            version=1,
        )
    )
    await session.flush()
    stub.state.calendar(CAL)
    return account.id


async def _sync(
    session: AsyncSession, stub: GoogleStub, account_id: uuid.UUID, clock: SettableClock
) -> Result:
    provider = provider_for(stub)
    return await sync_account(_Beside(session), account_id, provider, clock)  # type: ignore[arg-type]


def _sent(stub: GoogleStub) -> str:
    """Everything the round sent to Google: paths, queries and bodies."""
    return json.dumps(
        [[r.method, r.path, r.query, r.body] for r in stub.state.log], ensure_ascii=False
    )


async def test_a_team_calendar_is_never_mirrored_to_google(
    private_event: PrivateEvent,
    session: AsyncSession,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    p = private_event
    calendar_id = uuid.UUID(p.calendar["id"])
    account_id = await _google(
        session, google_egress, p.reader, calendar_id, p.space.id, clock.now()
    )
    result = await _sync(session, google_egress, account_id, clock)
    assert result.counts[LINK_REFUSED] == 1
    assert [r.path for r in google_egress.state.log] == [
        "/calendar/v3/users/me/calendarList/primary"
    ]
    assert SECRET not in _sent(google_egress)


async def test_an_admins_private_event_in_her_calendar_never_reaches_google(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    p = private_event
    admin = await make_user(SystemRole.ADMIN)
    calendar_id, space_id = await _own_calendar(session, p.reader)
    account_id = await _google(session, google_egress, p.reader, calendar_id, space_id, clock.now())
    content: dict[str, Any] = {
        "location": f"{SECRET}-Ort",
        "description": f"{SECRET}-Text",
        "visibility": EventVisibility.PRIVATE,
    }
    async with written_before_a4(session, calendar_id):
        await EventService(session).create(
            await actor_of(session, admin),
            calendar_id,
            NewEvent(f"{SECRET}-Titel", WEEKLY, **content),
        )
    assert (await _sync(session, google_egress, account_id, clock)).outcome == "synced"
    assert google_egress.state.requests("POST") == []
    assert google_egress.state.requests("PATCH") == []
    assert SECRET not in _sent(google_egress)


async def test_an_occurrence_made_private_goes_to_google_as_an_exdate_alone(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    p = private_event
    as_admin = await actor_of(session, await make_user(SystemRole.ADMIN))
    calendar_id, space_id = await _own_calendar(session, p.reader)
    account_id = await _google(session, google_egress, p.reader, calendar_id, space_id, clock.now())
    events = EventService(session)
    async with written_before_a4(session, calendar_id):
        series = await events.create(as_admin, calendar_id, NewEvent("Reihe", WEEKLY))
    series_id, version = series.id, series.version
    await _sync(session, google_egress, account_id, clock)
    rid = CalendarEventLink.remote_id_for(series_id, 0)
    assert google_egress.state.calendars[CAL].events[rid]["summary"] == "Reihe"
    secret = {"title": f"{SECRET}-Titel", "visibility": "private"}
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            series_id,
            Change(secret),
            scope=Scope.THIS,
            occurrence="2026-11-30T10:00:00",
            version=version,
        )
    await _mark_all(session)
    assert (await _sync(session, google_egress, account_id, clock)).outcome == "synced"
    held = google_egress.state.calendars[CAL].events
    assert [k for k in held if k.startswith(f"{rid}_")] == []  # no instance written
    assert "EXDATE;TZID=Europe/Berlin:20261130T100000" in held[rid]["recurrence"]
    assert SECRET not in _sent(google_egress)
    links = (await session.execute(CalendarEventLink.__table__.select())).all()
    assert [row.state for row in links] == [EventLinkState.SYNCED]
