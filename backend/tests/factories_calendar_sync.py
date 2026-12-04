"""Linked calendars for tests (plan M10 task 13b), on the real database (the engine
opens its own transactions): `linked` makes the organisation's sync switch on, the
member's CalDAV-style access (a header connector of purpose `calendar`), an account,
an `external` calendar in her personal space and its link to a remote calendar of the
fake provider; `draft` and `weekly` make remote events; `sync` runs one round;
`masters` reads the calendar's live series and single events."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.ical.drafts import Content, EventDraft, OverrideDraft
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind, CalendarSetting
from app.modules.calendars.recurrence import Series
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.engine import Result, sync_account
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    LinkMode,
    Provider,
)
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User
from app.worker.dispatcher import Dispatcher
from tests.factories_purposes import calendar_connector
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

T0 = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
ORIGIN = "https://caldav.example.com"


@dataclass
class Linked:
    org_id: uuid.UUID
    user_id: uuid.UUID
    account_id: uuid.UUID
    link_id: uuid.UUID
    calendar_id: uuid.UUID
    space_id: uuid.UUID
    remote: str


async def switch(real_db: RealDb, enabled: bool) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(CalendarSetting, real_db.org_id)
        if row is None:
            session.add(CalendarSetting(org_id=real_db.org_id, sync_enabled=enabled))
        else:
            row.sync_enabled = enabled


async def linked(
    real_db: RealDb,
    provider: FakeCalendarProvider | None,
    clock: SettableClock,
    *,
    mode: LinkMode = LinkMode.TWO_WAY,
    remote: str | None = None,
    email: str | None = None,
    origins: list[str] | None = None,
) -> Linked:
    """The member's (or `email`'s) account and one link, due at the clock's time (the
    remote calendar made in the fake provider, if one is given; `origins` the
    account's, `ORIGIN` unless named)."""
    await switch(real_db, True)
    remote = remote or f"cal-{uuid.uuid4().hex[:8]}"
    if provider is not None:
        provider.calendar(remote)
    async with real_db.database.session_factory() as session, session.begin():
        user = await session.scalar(
            select(User).where(User.email == (email or real_db.member_email))
        )
        assert user is not None
        space = await session.scalar(
            select(Space).where(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == user.id)
        )
        assert space is not None
        connector = await calendar_connector(session, user)
        account = CalendarAccount(
            org_id=user.org_id,
            user_id=user.id,
            provider=Provider.CALDAV,
            connector_id=connector.id,
            origins=origins or [ORIGIN],
            next_sync_at=clock.now(),
            version=1,
        )
        calendar = Calendar(
            org_id=user.org_id,
            space_id=space.id,
            name="Extern",
            color=CalendarColor.TEAL,
            kind=CalendarKind.EXTERNAL,
            time_zone="Europe/Berlin",
            version=1,
        )
        session.add_all([account, calendar])
        await session.flush()
        link = CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar.id,
            space_id=space.id,
            remote_id=remote,
            mode=mode,
            version=1,
        )
        session.add(link)
        await session.flush()
        return Linked(user.org_id, user.id, account.id, link.id, calendar.id, space.id, remote)


def draft(
    title: str = "Termin",
    start: datetime = datetime(2026, 11, 23, 10, 0),
    *,
    uid: str | None = None,
    hours: int = 1,
    rrule: str | None = None,
    overrides: tuple[OverrideDraft, ...] = (),
    **content: object,
) -> EventDraft:
    """A remote event in Berlin's wall time."""
    series = Series(start, timedelta(hours=hours), "Europe/Berlin", False, rrule)
    return EventDraft(
        uid or f"{uuid.uuid4()}@remote.example.com",
        series,
        Content(title=title, **content),  # type: ignore[arg-type]
        overrides=overrides,
    )


async def sync(
    real_db: RealDb, provider: FakeCalendarProvider, at: Linked, clock: SettableClock
) -> Result:
    return await sync_account(real_db.database, at.account_id, provider, clock)


async def masters(real_db: RealDb, calendar_id: uuid.UUID) -> list[CalendarEvent]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarEvent)
            .where(
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
            )
            .order_by(CalendarEvent.starts_at, CalendarEvent.id)
        )
        return list(found.all())


async def rows_in(real_db: RealDb, calendar_id: uuid.UUID) -> list[CalendarEvent]:
    """Every row of the calendar, tombstones and overrides too."""
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarEvent).where(CalendarEvent.calendar_id == calendar_id)
        )
        return list(found.all())


async def event_links(real_db: RealDb, link_id: uuid.UUID) -> list[CalendarEventLink]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarEventLink)
            .where(CalendarEventLink.link_id == link_id)
            .order_by(CalendarEventLink.remote_id)
        )
        return list(found.all())


async def conflicts(real_db: RealDb) -> list[CalendarSyncConflict]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarSyncConflict).order_by(CalendarSyncConflict.created_at)
        )
        return list(found.all())


async def account_of(real_db: RealDb, account_id: uuid.UUID) -> CalendarAccount:
    async with real_db.database.session_factory() as session:
        found = await session.get(CalendarAccount, account_id)
        assert found is not None
        return found


async def link_of(real_db: RealDb, link_id: uuid.UUID) -> CalendarLink:
    async with real_db.database.session_factory() as session:
        found = await session.get(CalendarLink, link_id)
        assert found is not None
        return found


async def drain(real_db: RealDb) -> None:
    """Every outbox event through the handlers (the worker's part)."""
    import app.worker.handlers  # noqa: F401, PLC0415 -- registers the handlers

    await Dispatcher(real_db.database).drain()


async def change(
    real_db: RealDb,
    event_id: uuid.UUID,
    *,
    scope: Scope = Scope.ALL,
    occurrence: str | None = None,
    **values: object,
) -> None:
    """The person changes the event (API names; the whole of it unless `scope` and
    `occurrence` say), then the worker marks it."""
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        actor = await person(session, event.organizer_id)
        await EventService(session).update(
            actor,
            event_id,
            Change(values),
            scope=scope,
            occurrence=occurrence,
            version=event.version,
        )
    await drain(real_db)


async def delete(real_db: RealDb, event_id: uuid.UUID) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        actor = await person(session, event.organizer_id)
        await EventService(session).delete(
            actor, event_id, scope=Scope.ALL, occurrence=None, version=event.version
        )
    await drain(real_db)


async def make(real_db: RealDb, at: Linked, title: str = "Hier", **times: object) -> uuid.UUID:
    """The person makes an event in the linked calendar."""
    when = Times(
        starts_at=times.get("starts_at", datetime(2026, 11, 24, 9, 0, tzinfo=UTC)),  # type: ignore[arg-type]
        ends_at=times.get("ends_at", datetime(2026, 11, 24, 10, 0, tzinfo=UTC)),  # type: ignore[arg-type]
        tzid="Europe/Berlin",
        rrule=times.get("rrule"),  # type: ignore[arg-type]
    )
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        made = await EventService(session).create(actor, at.calendar_id, NewEvent(title, when))
        made_id = made.id
    await drain(real_db)
    return made_id


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeCalendarProvider:
    """The provider in memory; the secret key set (an access is stored `enc:`)."""
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    return FakeCalendarProvider()


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(T0)
