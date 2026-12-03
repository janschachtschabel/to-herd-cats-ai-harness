"""The private event on the conflict list (plan M10 task 13c): the list shows a person
only versions kept for her, which hold only what she saw in full (R13b-1; who sees a
kept version: `test_calendar_conflicts.py`). A series of her linked calendar holding
an occurrence an admin made private: the remote state that wins cannot be written over
that occurrence, so nothing is kept and the list stays empty, the secret nowhere."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.event_times import Times
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, actor_of, logged_in
from tests.factories_calendar_sync import clock, fake
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider, retitled
from tests.test_private_path_sync import (
    _account,
    _mark_all,
    _own_calendar,
    _sync,
    written_before_a4,
)

__all__ = ["clock", "fake"]  # fixtures

CONFLICTS = "/api/calendar/conflicts"
WEEKLY = Times(
    starts_at=datetime(2026, 11, 23, 9, 0, tzinfo=UTC),
    ends_at=datetime(2026, 11, 23, 10, 0, tzinfo=UTC),
    tzid="Europe/Berlin",
    rrule="FREQ=WEEKLY;COUNT=4",
)


async def test_a_conflict_over_an_occurrence_she_does_not_see_keeps_nothing(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    make_client: object,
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
    await _sync(session, fake, account_id, clock)
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            series.id,
            Change({"title": f"{SECRET}-Titel", "visibility": "private"}),
            scope=Scope.THIS,
            occurrence="2026-11-30T10:00:00",
            version=series.version,
        )
    stored = await events.get(as_admin, series.id)
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            series.id,
            Change({"description": "hier geändert"}),
            scope=Scope.ALL,
            occurrence=None,
            version=stored.event.version,
        )
    await _mark_all(session)
    [(rid, sent)] = fake.live(remote).items()
    fake.edit(remote, rid, retitled(sent, "Dort geändert"))  # both sides changed
    result = await _sync(session, fake, account_id, clock)
    assert (result.counts["conflict_remote_wins"], result.counts["skipped"]) == (1, 1)
    assert (await session.scalars(select(CalendarSyncConflict.id))).all() == []
    for client in (p.reader_client, await logged_in(make_client, admin)):
        listed = await client.get(CONFLICTS)
        assert listed.status_code == 200, listed.text
        assert listed.json()["items"] == [] and SECRET not in listed.text
