"""How a linked event settles (review of M10 task 13b): a refused `If-Match` reads the
object again (R13b-9), a change made while a round ran goes out at once (R13b-10), an
unsent deletion outlives the tombstone upkeep (R13b-11), a row that no longer reads is
skipped, the provider's alarms come only with a new event (R13b-8), and the people
invited are told when the provider deletes an event."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update

from app.core.outbox import EventOutbox
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.sync import marks
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState
from app.modules.calendars.sync.provider import PreconditionFailed
from app.modules.users.models import User
from app.worker.upkeep import remove_expired
from tests.factories_calendar_sync import (
    account_of,
    change,
    clock,
    conflicts,
    delete,
    draft,
    drain,
    event_links,
    fake,
    link_of,
    linked,
    make,
    masters,
    rows_in,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def test_a_refused_if_match_reads_the_object_again_and_sends_the_change(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Dort"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Dort, von hier")
    fake.fail("put", PreconditionFailed())
    refused = await sync(real_db, fake, at, clock)
    assert refused.counts["precondition_failed"] == 1
    link = await link_of(real_db, at.link_id)
    [known] = await event_links(real_db, at.link_id)
    assert (link.sync_token, known.etag, known.state) == (None, None, EventLinkState.DIRTY)
    again = await sync(real_db, fake, at, clock)  # a full read meets it
    assert again.counts["pushed"] == 1
    assert fake.live(at.remote)[rid].content.title == "Dort, von hier"


async def test_an_event_made_while_a_round_ran_makes_the_account_due_at_once(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    await make(real_db, at, "Erst")
    made: list[object] = []

    async def make_another(name: str) -> None:
        if name == "put" and not made:
            made.append(await make(real_db, at, "Währenddessen"))

    fake.before_call = make_another
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    assert made
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()
    fake.before_call = None
    await sync(real_db, fake, at, clock)
    assert sorted(d.content.title for d in fake.live(at.remote).values()) == [
        "Erst",
        "Währenddessen",
    ]
    nothing_left = await account_of(real_db, at.account_id)
    assert nothing_left.next_sync_at == clock.now() + timedelta(minutes=5)


async def test_an_unsent_deletion_outlives_the_tombstone_upkeep(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    made = await make(real_db, at, "Weg")
    await sync(real_db, fake, at, clock)
    await delete(real_db, made)  # the account is not synced for long
    later = datetime.now(UTC) + timedelta(days=40)
    async with real_db.database.session_factory() as session, session.begin():
        assert await remove_expired(session, "calendar_event", later, 100) == 0
    assert [row.id for row in await rows_in(real_db, at.calendar_id)] == [made]
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarEventLink)
            .where(CalendarEventLink.event_id == made)
            .values(state=EventLinkState.SYNCED)
        )
    async with real_db.database.session_factory() as session, session.begin():
        assert await remove_expired(session, "calendar_event", later, 100) == 1


async def test_a_row_that_no_longer_reads_is_skipped_never_deleted_remotely(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    made = await make(real_db, at, "Reihe", rrule="FREQ=WEEKLY;COUNT=3")
    await sync(real_db, fake, at, clock)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarEvent).where(CalendarEvent.id == made).values(rrule="FREQ=SECONDLY")
        )
        await session.execute(
            update(CalendarEventLink)
            .where(CalendarEventLink.event_id == made)
            .values(state=EventLinkState.DIRTY)
        )
    result = await sync(real_db, fake, at, clock)
    assert result.counts["skipped_unreadable"] == 2  # its echo read, and its send
    assert "delete" not in fake.calls
    assert [d.content.title for d in fake.live(at.remote).values()] == ["Reihe"]


async def _reminders(real_db: RealDb) -> list[int]:
    async with real_db.database.session_factory() as session:
        return sorted((await session.scalars(select(CalendarEventReminder.minutes))).all())


async def test_the_providers_alarms_come_only_with_a_new_event(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    first = replace(draft("Dort", datetime(2027, 3, 1, 10, 0)), alarms=(15,))
    rid = fake.add(at.remote, first)
    await sync(real_db, fake, at, clock)
    assert await _reminders(real_db) == [15]
    fake.edit(
        at.remote, rid, replace(first, alarms=(30,), content=replace(first.content, title="2"))
    )
    await sync(real_db, fake, at, clock)
    assert await _reminders(real_db) == [15]


async def test_the_people_invited_are_told_when_the_provider_deletes_the_event(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Dort", datetime(2027, 3, 1, 10, 0)))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        owner_id = owner.id
        actor = await person(session, at.user_id)
        await InvitationService(session).set_attendees(
            actor, event.id, [Invitee(Kind.USER, id=owner_id)], version=event.version
        )
    await drain(real_db)
    fake.remove(at.remote, rid)
    await sync(real_db, fake, at, clock)
    assert await masters(real_db, at.calendar_id) == []
    async with real_db.database.session_factory() as session:
        told = await session.scalars(
            select(EventOutbox.payload).where(EventOutbox.type == "activity.changed")
        )
        assert {"user_id": str(owner_id)} in list(told.all())


async def test_a_remote_state_too_old_for_the_full_read_is_given_up_not_written_over(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-check RC13b-2: a refused `If-Match`, then a full read that skips the object
    as too old: neither side is overwritten, the link is given up with a code and the
    account is not due at once for it."""
    monkeypatch.setattr(marks, "CLOCK", clock)
    at = await linked(real_db, fake, clock)
    there = draft("Dort", datetime(2026, 11, 23, 10, 0))
    rid = fake.add(at.remote, there)
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Hier geändert")
    moved: list[bool] = []

    async def move_away(name: str) -> None:
        if name == "put" and not moved:
            moved.append(True)
            fake.edit(at.remote, rid, draft("Alt", datetime(2024, 1, 8, 10, 0), uid=there.uid))

    fake.before_call = move_away
    assert (await sync(real_db, fake, at, clock)).counts["precondition_failed"] == 1
    fake.before_call = None
    given_up = await sync(real_db, fake, at, clock)
    assert given_up.counts["too_old"] == 1
    assert given_up.counts["calendar_sync.remote_refused"] == 1
    assert fake.live(at.remote)[rid].content.title == "Alt"
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Hier geändert"]
    assert await conflicts(real_db) == []
    row = await account_of(real_db, at.account_id)
    assert row.next_sync_at == clock.now() + timedelta(minutes=5)


async def test_a_remote_state_the_import_refuses_is_given_up_until_a_read_takes_one(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    """Re-check RC13b-2: a remote change the import refuses leaves no ETag to send
    under; the change here is never sent without `If-Match` (no blind write over the
    remote one), nothing is kept, and a later remote state the read takes settles it."""
    at = await linked(real_db, fake, clock)
    uid = "rc13b-2-fix@remote.example.com"
    rid = fake.add(at.remote, draft("Dort", uid=uid))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    fake.edit(at.remote, rid, draft("Dort, sehr lang", uid=uid, hours=24 * 400))
    assert (await sync(real_db, fake, at, clock)).counts["skipped"] == 1
    await change(real_db, event.id, title="Hier geändert")
    for _ in range(3):
        result = await sync(real_db, fake, at, clock)
    assert result.counts["calendar_sync.remote_refused"] == 1
    assert fake.live(at.remote)[rid].content.title == "Dort, sehr lang"
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Hier geändert"]
    assert await conflicts(real_db) == []
    row = await account_of(real_db, at.account_id)
    assert row.next_sync_at == clock.now() + timedelta(minutes=5)
    fake.edit(at.remote, rid, draft("Dort, wieder kurz", uid=uid))
    await sync(real_db, fake, at, clock)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Dort, wieder kurz"]
    assert len(await conflicts(real_db)) == 1  # the change here, kept
