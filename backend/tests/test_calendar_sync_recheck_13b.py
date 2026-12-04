"""Re-check of the fix wave of M10 task 13b (branch m10-task13b-fix, d87700e): what
the fixes opened. Each test fails on d87700e for the cause its docstring names; the
last one passes and only closes a gap in `test_private_path_sync.py`."""

import json
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.principal import SystemRole
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, actor_of
from tests.factories_calendar_sync import (
    change,
    clock,
    conflicts,
    draft,
    fake,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider
from tests.test_private_path_sync import (
    WEEKLY,
    _account,
    _mark_all,
    _own_calendar,
    _sent,
    _sync,
    written_before_a4,
)

__all__ = ["clock", "fake"]  # fixtures


async def test_rc13b_1_a_full_read_keeps_an_event_whose_etag_is_too_long(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """`pull._apply` marks only the fitting items as met (`mark_met(..., fitting)`),
    so a known object whose ETag is now longer than its column counts as gone at the
    end of a full read and its event is deleted here outright, though the provider
    still holds it. The module says: what the read met, skipped alike, is not gone."""
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort"]
    fake.remote[at.remote].objects[rid].etag = '"' + "e" * 300 + '"'
    fake.expire(at.remote)
    result = await sync(real_db, fake, at, clock)
    assert result.counts["full_read"] == 1 and result.counts["skipped_too_long"] == 1
    assert rid in fake.live(at.remote)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort"]


async def test_rc13b_2_a_remote_state_not_taken_is_never_written_over_blind(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """A remote change the import refuses is skipped and leaves the old base. A change
    here then gets a refused `If-Match`; `push._read_again` forgets the ETag; the full
    read decides a conflict but writes nothing and takes no ETag; the link stays
    `dirty` with no ETag and the same round sends it with `etag=None`, which the
    provider's contract reads as a create: on the fake (and any provider that writes
    over a held id) the remote change is written over with no conflict kept; on one
    that refuses, every round is a full read and a refused send for good."""
    at = await linked(real_db, fake, clock)
    uid = "rc13b-2@remote.example.com"
    rid = fake.add(at.remote, draft("Dort", uid=uid))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    fake.edit(at.remote, rid, draft("Dort, sehr lang", uid=uid, hours=24 * 400))
    refused = await sync(real_db, fake, at, clock)
    assert refused.counts["skipped"] == 1  # over 366 days: the import leaves it out
    await change(real_db, event.id, title="Hier geändert")
    await sync(real_db, fake, at, clock)  # the refused If-Match
    await sync(real_db, fake, at, clock)  # the full read, then the send
    remote = fake.live(at.remote)[rid]
    kept = await conflicts(real_db)
    assert remote.content.title == "Dort, sehr lang" or kept, (
        "the remote change was written over without If-Match and without a conflict"
    )


async def test_rc13b_3_a_remote_deletion_never_removes_an_occurrence_she_does_not_see(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    fake: FakeCalendarProvider,
    clock: SettableClock,
) -> None:
    """Here she may not delete a series holding an occurrence she does not see in full
    (403 `event.private`, `series_reach.require_full_sight`), and a remote *change* of
    such a series is refused by the import (`ical.private_untouched`). A remote
    *deletion* goes through `local.delete_local` → `remove_outright` with no such
    check: the other person's private occurrence is deleted outright."""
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
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            series_id,
            Change({"title": f"{SECRET}-Titel", "visibility": "private"}),
            scope=Scope.THIS,
            occurrence="2026-11-30T10:00:00",
            version=version,
        )
    await _sync(session, fake, account_id, clock)
    assert SECRET not in _sent(fake, remote)
    # Here she is refused:
    stored = await session.get(CalendarEvent, series_id)
    assert stored is not None
    with pytest.raises(AppError) as refused:
        async with session.begin_nested():
            await events.delete(
                await actor_of(session, p.reader),
                series_id,
                scope=Scope.ALL,
                occurrence=None,
                version=stored.version,
            )
    assert refused.value.code == "event.private"
    # Through her provider she is not:
    [rid] = fake.live(remote)
    fake.remove(remote, rid)
    await _sync(session, fake, account_id, clock)
    titles = (
        await session.scalars(
            select(CalendarEvent.title)
            .where(CalendarEvent.calendar_id == calendar_id)
            .execution_options(populate_existing=True)
        )
    ).all()
    assert f"{SECRET}-Titel" in titles


async def test_gap_an_event_made_private_after_it_was_sent_is_deleted_at_her_provider(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    fake: FakeCalendarProvider,
    clock: SettableClock,
) -> None:
    """Passes: the ruling's "linked before: deleted remotely like a row that is gone"
    had no test. The admin's public event is sent, then made private with new words:
    the remote object goes and the words never arrive."""
    p = private_event
    admin = await make_user(SystemRole.ADMIN)
    as_admin = await actor_of(session, admin)
    calendar_id, space_id = await _own_calendar(session, p.reader)
    account_id, remote = await _account(session, p.reader, calendar_id, space_id, clock.now())
    fake.calendar(remote)
    events = EventService(session)
    async with written_before_a4(session, calendar_id):
        made = await events.create(as_admin, calendar_id, NewEvent("Offen", WEEKLY))
    made_id, version = made.id, made.version
    await _sync(session, fake, account_id, clock)
    assert [d.content.title for d in fake.live(remote).values()] == ["Offen"]
    async with written_before_a4(session, calendar_id):
        await events.update(
            as_admin,
            made_id,
            Change({"title": f"{SECRET}-Titel", "visibility": "private"}),
            scope=Scope.ALL,
            occurrence=None,
            version=version,
        )
    await _mark_all(session)
    clock.advance(timedelta(hours=2))
    await _sync(session, fake, account_id, clock)
    assert fake.live(remote) == {}
    assert SECRET not in json.dumps(
        [repr(o.draft) for o in fake.remote[remote].objects.values()], ensure_ascii=False
    )
