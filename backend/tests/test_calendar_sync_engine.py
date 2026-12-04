"""The sync engine against a provider in memory (plan M10 decisions 12 to 14, task
13b): pulling, pushing, no echo, conflicts, deletions."""

from dataclasses import replace

import pytest
from sqlalchemy import select

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.sync.models import EventLinkState
from tests.factories_calendar_sync import (
    change,
    clock,
    conflicts,
    delete,
    draft,
    event_links,
    fake,
    linked,
    make,
    masters,
    rows_in,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider, retitled

__all__ = ["clock", "fake"]  # fixtures


async def test_a_remote_event_is_pulled_into_the_linked_calendar(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Planung", rrule="FREQ=WEEKLY;COUNT=3"))
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == "synced" and result.counts["pulled"] == 1
    [event] = await masters(real_db, at.calendar_id)
    assert (event.title, event.rrule, event.organizer_id) == (
        "Planung",
        "FREQ=WEEKLY;COUNT=3",
        at.user_id,
    )
    [link] = await event_links(real_db, at.link_id)
    assert (link.remote_id, link.event_id, link.state) == (rid, event.id, EventLinkState.SYNCED)
    assert fake.accesses[0].origins == ("https://caldav.example.com",)


async def test_a_pull_then_push_round_trip_leaves_nothing_to_do(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Von dort"))
    await sync(real_db, fake, at, clock)
    made = await make(real_db, at, "Von hier")
    first = await sync(real_db, fake, at, clock)
    assert first.counts["pushed"] == 1
    assert {d.content.title for d in fake.live(at.remote).values()} == {"Von dort", "Von hier"}
    fake.calls.clear()
    again = await sync(real_db, fake, at, clock)  # reads its own write back: nothing
    assert fake.calls == ["changes"]
    assert again.counts["pushed"] == again.counts["pulled"] == 0
    links = await event_links(real_db, at.link_id)
    assert {link.state for link in links} == {EventLinkState.SYNCED}
    assert made in {link.event_id for link in links}


async def test_a_reminder_or_an_internal_response_causes_no_push_and_no_conflict(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Planung"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(CalendarEvent, event.id)
        assert row is not None
        row.version += 1  # what an answer of someone of the system does
        session.add(
            CalendarEventReminder(
                org_id=row.org_id,
                event_id=row.id,
                user_id=at.user_id,
                minutes=30,
                next_at=None,
            )
        )
    await change(real_db, event.id, busy=True)  # no change of content: an update all the same
    fake.calls.clear()
    result = await sync(real_db, fake, at, clock)
    assert "put" not in fake.calls
    assert result.counts["pushed"] == 0 and await conflicts(real_db) == []
    [link] = await event_links(real_db, at.link_id)
    assert link.state == EventLinkState.SYNCED


async def test_a_local_change_goes_out_with_if_match(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Neu")
    [link] = await event_links(real_db, at.link_id)
    assert link.state == EventLinkState.DIRTY
    result = await sync(real_db, fake, at, clock)
    assert result.counts["pushed"] == 1
    assert fake.live(at.remote)[rid].content.title == "Neu"
    assert fake.creates == 0  # written over its object, never a second one


async def test_both_changed_keeps_the_local_version_as_a_conflict(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Hier geändert")
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Dort geändert"))
    result = await sync(real_db, fake, at, clock)
    assert result.counts["conflict_remote_wins"] == 1
    [now] = await masters(real_db, at.calendar_id)
    assert now.title == "Dort geändert"  # the remote state wins
    assert fake.live(at.remote)[rid].content.title == "Dort geändert"  # nothing sent over it
    [kept] = await conflicts(real_db)
    assert (kept.user_id, kept.account_id, kept.event_id) == (at.user_id, at.account_id, event.id)
    assert kept.kept["event"]["title"] == "Hier geändert" and not kept.remote_deleted


async def test_remote_delete_against_a_local_change_is_a_conflict(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Hier geändert")
    fake.remove(at.remote, rid)
    await sync(real_db, fake, at, clock)
    assert await masters(real_db, at.calendar_id) == []
    [kept] = await conflicts(real_db)
    assert kept.remote_deleted and kept.event_id is None
    assert kept.kept["event"]["title"] == "Hier geändert"


async def test_a_remote_deletion_leaves_no_tombstone(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Weg"))
    await sync(real_db, fake, at, clock)
    fake.remove(at.remote, rid)
    await sync(real_db, fake, at, clock)
    assert await rows_in(real_db, at.calendar_id) == []
    assert await event_links(real_db, at.link_id) == []


async def test_a_local_deletion_goes_out_and_then_leaves_no_tombstone(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Weg"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await delete(real_db, event.id)
    assert len(await rows_in(real_db, at.calendar_id)) == 1  # a tombstone until it went out
    await sync(real_db, fake, at, clock)
    assert rid not in fake.live(at.remote)
    assert await rows_in(real_db, at.calendar_id) == []
    assert await event_links(real_db, at.link_id) == []


async def test_a_remote_change_against_a_local_deletion_keeps_the_deletion(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Alt"))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    await delete(real_db, event.id)
    fake.edit(at.remote, rid, retitled(fake.live(at.remote)[rid], "Dort geändert"))
    await sync(real_db, fake, at, clock)
    assert rid not in fake.live(at.remote) and await conflicts(real_db) == []
    assert await masters(real_db, at.calendar_id) == []


async def test_a_rewritten_remote_object_only_renews_its_etag(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Gleich"))
    await sync(real_db, fake, at, clock)
    [before] = await event_links(real_db, at.link_id)
    fake.rewrite(at.remote, rid)
    result = await sync(real_db, fake, at, clock)
    [after] = await event_links(real_db, at.link_id)
    assert result.counts["pulled"] == 0 and result.counts["nothing"] == 1
    assert after.etag != before.etag and after.content_hash == before.content_hash
    [event] = await masters(real_db, at.calendar_id)
    await change(real_db, event.id, title="Danach")  # the new ETag is the one matched
    assert (await sync(real_db, fake, at, clock)).counts["pushed"] == 1


async def test_a_lost_answer_never_makes_a_second_remote_object(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.modules.calendars.sync import push

    at = await linked(real_db, fake, clock)
    await make(real_db, at, "Einmal")

    async def lost(*_args: object) -> None:
        raise RuntimeError("worker lost")

    sent = push._sent
    monkeypatch.setattr(push, "_sent", lost)
    assert (await sync(real_db, fake, at, clock)).outcome == "failed"
    [link] = await event_links(real_db, at.link_id)
    assert link.state == EventLinkState.PENDING and fake.creates == 1
    monkeypatch.setattr(push, "_sent", sent)
    await sync(real_db, fake, at, clock)
    assert fake.creates == 1 and len(fake.live(at.remote)) == 1
    [link] = await event_links(real_db, at.link_id)
    assert link.state == EventLinkState.SYNCED


async def test_a_remote_id_taken_for_good_gets_a_new_generation(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    made = await make(real_db, at, "Neu")
    fake.add(at.remote, draft("x"), remote_id=f"{made.hex}0")
    fake.remove(at.remote, f"{made.hex}0")
    await sync(real_db, fake, at, clock)
    [link] = await event_links(real_db, at.link_id)
    assert (link.generation, link.remote_id, link.state) == (
        1,
        f"{made.hex}1",
        EventLinkState.SYNCED,
    )
    assert list(fake.live(at.remote)) == [f"{made.hex}1"]


async def test_a_series_with_an_override_is_pulled_whole_and_a_dropped_override_leaves_no_tombstone(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    series = draft("Reihe", rrule="FREQ=DAILY;COUNT=3")
    moved = replace(
        series,
        series=replace(series.series, start=series.series.start.replace(hour=12), rrule=None),
    )
    from app.modules.calendars.ical.drafts import OverrideDraft

    over = OverrideDraft(
        series.series.start.replace(day=24), moved.series, replace(series.content, title="Später")
    )
    rid = fake.add(at.remote, replace(series, overrides=(over,)))
    await sync(real_db, fake, at, clock)
    rows = await rows_in(real_db, at.calendar_id)
    assert sorted(r.title for r in rows) == ["Reihe", "Später"]
    fake.edit(at.remote, rid, series)
    await sync(real_db, fake, at, clock)
    assert [r.title for r in await rows_in(real_db, at.calendar_id)] == ["Reihe"]


async def test_no_event_content_reaches_another_calendar(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Nur hier"))
    await sync(real_db, fake, at, clock)
    async with real_db.database.session_factory() as session:
        others = await session.scalars(
            select(CalendarEvent).where(CalendarEvent.calendar_id != at.calendar_id)
        )
        assert others.all() == []
