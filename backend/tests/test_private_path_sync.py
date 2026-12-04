"""The private event on the sync path (plan M10 review focus 2, task 13b; review
R13b-1): what reaches the account's provider (every draft it is sent) and what a
conflict keeps for her is only what she sees in full by the lists' rule. The shared
private event lies in a team calendar, which no link may mirror: nothing of it is read
or sent. In her own linked calendar, an admin's private event (busy only for her) is
never sent, and an occurrence an admin made private in a series she sees is left out
(an EXDATE) of what is sent and of what a conflict keeps.

The engine opens its own transactions; here they are savepoints on the test's
connection (`_Beside`), so it sees the fixture's rows."""

import json
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.principal import SystemRole
from app.modules.calendars.event_models import EventVisibility
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.models import Calendar, CalendarColor, CalendarKind, CalendarSetting
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.engine import LINK_REFUSED, Result, sync_account
from app.modules.calendars.sync.local import HIDDEN
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkMode,
    Provider,
)
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, actor_of
from tests.factories_calendar_sync import ORIGIN, clock, fake
from tests.factories_purposes import calendar_connector
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures

WEEKLY = Times(
    starts_at=datetime(2026, 11, 23, 9, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 23, 10, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
    rrule="FREQ=WEEKLY;COUNT=4",
)


class _Beside:
    """A `Database` whose sessions are savepoints on the test session's connection."""

    def __init__(self, session: AsyncSession) -> None:
        self.session_factory = async_sessionmaker(
            bind=session.bind, join_transaction_mode="create_savepoint", expire_on_commit=False
        )


async def _account(
    session: AsyncSession, user: User, calendar_id: uuid.UUID, space_id: uuid.UUID, now: datetime
) -> tuple[uuid.UUID, str]:
    setting = await session.get(CalendarSetting, user.org_id)
    if setting is None:
        session.add(CalendarSetting(org_id=user.org_id, sync_enabled=True))
    else:
        setting.sync_enabled = True
    connector = await calendar_connector(session, user)
    account = CalendarAccount(
        org_id=user.org_id,
        user_id=user.id,
        provider=Provider.CALDAV,
        connector_id=connector.id,
        origins=[ORIGIN],
        next_sync_at=now,
        version=1,
    )
    session.add(account)
    await session.flush()
    remote = f"cal-{uuid.uuid4().hex[:8]}"
    session.add(
        CalendarLink(
            org_id=user.org_id,
            account_id=account.id,
            calendar_id=calendar_id,
            space_id=space_id,
            remote_id=remote,
            mode=LinkMode.TWO_WAY,
            version=1,
        )
    )
    await session.flush()
    return account.id, remote


async def _own_calendar(session: AsyncSession, user: User) -> tuple[uuid.UUID, uuid.UUID]:
    space = await session.scalar(
        select(Space).where(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == user.id)
    )
    assert space is not None
    calendar = Calendar(
        org_id=user.org_id,
        space_id=space.id,
        name="Extern",
        color=CalendarColor.TEAL,
        kind=CalendarKind.EXTERNAL,
        time_zone="Europe/Berlin",
        version=1,
    )
    session.add(calendar)
    await session.flush()
    return calendar.id, space.id


@asynccontextmanager
async def written_before_a4(session: AsyncSession, calendar_id: uuid.UUID) -> AsyncIterator[None]:
    """Another's write in her linked calendar, refused since review M10b-A-4 (only the
    link's person writes there): made as while the calendar was local, as rows written
    before may be, so that what such a row holds is still proven never sent."""
    calendar = await session.get(Calendar, calendar_id)
    assert calendar is not None
    calendar.kind = CalendarKind.LOCAL
    await session.flush()
    try:
        yield
    finally:
        calendar.kind = CalendarKind.EXTERNAL
        await session.flush()


async def _sync(
    session: AsyncSession, fake: FakeCalendarProvider, account_id: uuid.UUID, clock: SettableClock
) -> Result:
    return await sync_account(_Beside(session), account_id, fake, clock)  # type: ignore[arg-type]


def _sent(fake: FakeCalendarProvider, remote: str) -> str:
    return json.dumps([repr(d) for d in fake.live(remote).values()], ensure_ascii=False)


async def _mark_all(session: AsyncSession) -> None:
    """What the outbox handler does after a change here (no worker in this test)."""
    await session.execute(update(CalendarEventLink).values(state=EventLinkState.DIRTY))


async def test_a_team_calendar_is_never_mirrored(
    private_event: PrivateEvent,
    session: AsyncSession,
    fake: FakeCalendarProvider,
    clock: SettableClock,
) -> None:
    p = private_event
    account_id, remote = await _account(
        session, p.reader, uuid.UUID(p.calendar["id"]), p.space.id, clock.now()
    )
    fake.calendar(remote)
    result = await _sync(session, fake, account_id, clock)
    assert result.counts[LINK_REFUSED] == 1
    assert fake.calls == [] and fake.live(remote) == {}


async def test_an_admins_private_event_in_her_calendar_is_never_sent(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    fake: FakeCalendarProvider,
    clock: SettableClock,
) -> None:
    p = private_event
    admin = await make_user(SystemRole.ADMIN)
    calendar_id, space_id = await _own_calendar(session, p.reader)
    account_id, remote = await _account(session, p.reader, calendar_id, space_id, clock.now())
    fake.calendar(remote)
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
    assert (await _sync(session, fake, account_id, clock)).outcome == "synced"
    assert fake.creates == 0 and "put" not in fake.calls
    assert SECRET not in _sent(fake, remote)


async def test_an_occurrence_made_private_is_left_out_of_sends_and_holds_a_remote_deletion(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    fake: FakeCalendarProvider,
    clock: SettableClock,
) -> None:
    p = private_event
    admin = await make_user(SystemRole.ADMIN)
    as_admin = await actor_of(session, admin)
    calendar_id, space_id = await _own_calendar(session, p.reader)
    account_id, remote = await _account(session, p.reader, calendar_id, space_id, clock.now())
    fake.calendar(remote)
    events = EventService(session)
    async with written_before_a4(session, calendar_id):
        series = await events.create(as_admin, calendar_id, NewEvent("Reihe", WEEKLY))
    series_id, version = series.id, series.version
    await _sync(session, fake, account_id, clock)
    assert [d.content.title for d in fake.live(remote).values()] == ["Reihe"]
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
    await _sync(session, fake, account_id, clock)
    [sent] = fake.live(remote).values()
    assert sent.overrides == ()
    assert datetime(2026, 11, 30, 10, 0) in sent.series.exdates
    assert SECRET not in _sent(fake, remote)
    # Changed here and deleted there: a deletion reaching an occurrence she does not see
    # in full is not applied (re-check RC13b-3, as her own delete here is 403), nor kept.
    stored = await events.get(as_admin, series_id)
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            series_id,
            Change({"description": "neu"}),
            scope=Scope.ALL,
            occurrence=None,
            version=stored.event.version,
        )
    await _mark_all(session)
    [rid] = fake.live(remote)
    fake.remove(remote, rid)
    result = await _sync(session, fake, account_id, clock)
    assert result.counts[HIDDEN] == 1
    assert (await session.scalars(select(CalendarSyncConflict.kept))).all() == []
    stored = await events.get(as_admin, series_id)
    assert stored.event.deleted_at is None
    assert SECRET not in _sent(fake, remote)
