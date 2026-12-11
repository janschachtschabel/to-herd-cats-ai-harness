"""One lock order for linked calendars (review R13c-2, rulings on task 13c): connector →
account → link → event link → calendar. The outbox handler that marks a change here
(`sync/marks.on_change`) takes the account before the event link, so a person who edits
an event and unlinks its calendar right after never meets a deadlock."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text, update

from app.core.outbox import Event
from app.core.principal import Principal, PrincipalType
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.sync import links as links_module
from app.modules.calendars.sync import marks
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount
from tests.factories_calendar_sync import (
    clock,
    draft,
    event_links,
    fake,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def _waiting_on_a_lock(real_db: RealDb) -> bool:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            text(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                " AND wait_event_type = 'Lock'"
            )
        )
    return bool(found)


async def test_marking_a_change_never_deadlocks_with_unlinking(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    assert len(await event_links(real_db, at.link_id)) == 1
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(  # changed here: its hash differs, the handler marks it
            update(CalendarEvent).where(CalendarEvent.id == event.id).values(title="Neu")
        )
        await session.execute(  # not due before the mark: the handler brings it forward
            update(CalendarAccount)
            .where(CalendarAccount.id == at.account_id)
            .values(next_sync_at=datetime.now(UTC) + timedelta(days=1))
        )

    holds_account, go = asyncio.Event(), asyncio.Event()
    release = links_module.release

    async def held(*args: object, **kwargs: bool) -> None:
        holds_account.set()  # the account and the link are locked; event links next
        await go.wait()
        await release(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(links_module, "release", held)

    async def unlink() -> None:
        async with real_db.database.session_factory() as session, session.begin():
            actor = await person(session, at.user_id)
            service = LinkService(session, between=session.commit, clock=clock)
            await service.unlink(actor, at.link_id, keep_events=True)

    async def mark() -> None:
        changed = Event(
            id=uuid.uuid4(),
            org_id=at.org_id,
            type="calendar_event.updated",
            actor=Principal(PrincipalType.USER, at.user_id),
            space_id=at.space_id,
            subject_type="calendar_event",
            subject_id=event.id,
            payload={"calendar_id": str(at.calendar_id), "fields": ["title"]},
            created_at=datetime.now(UTC),
        )
        async with real_db.database.session_factory() as session, session.begin():
            await marks.on_change(session, changed)

    person_task = asyncio.create_task(unlink())
    handler_task: asyncio.Task[None] | None = None
    try:
        await asyncio.wait_for(holds_account.wait(), timeout=10)
        handler_task = asyncio.create_task(mark())
        for _ in range(500):  # the handler waits for the account
            if handler_task.done() or await _waiting_on_a_lock(real_db):
                break
            await asyncio.sleep(0.01)
        assert not handler_task.done(), "the handler never waited"
    finally:
        go.set()
    tasks = [person_task] if handler_task is None else [person_task, handler_task]
    outcomes = await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=30)
    failed = [str(o).splitlines()[0][:120] for o in outcomes if isinstance(o, BaseException)]
    assert failed == []
    assert await event_links(real_db, at.link_id) == []
