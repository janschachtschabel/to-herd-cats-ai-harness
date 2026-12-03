"""Whole sync rounds against the CalDAV stub (plan M10 task 15, decisions 13, 14 and
19): the engine of task 13b with the CalDAV provider, on the real database."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.sync import pull
from app.modules.calendars.sync.caldav import resources
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import Result, sync_account
from app.modules.calendars.sync.provider import Unavailable
from app.modules.messaging.notification_models import Notification
from tests.factories_calendar_sync import (
    Linked,
    change,
    clock,
    conflicts,
    draft,
    event_links,
    fake,
    linked,
    make,
    masters,
    rows_in,
)
from tests.factories_purposes import BASIC
from tests.real_db import RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock
from tests.test_caldav_resources import series_with_an_exception

__all__ = ["clock", "fake"]  # fixtures (`fake` sets the secret key)

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)


async def at_stub(real_db: RealDb, stub: CalDavStub, clock: SettableClock) -> Linked:
    return await linked(
        real_db, None, clock, remote=stub.state.url(WORK), origins=[stub.state.origin]
    )


async def round_(
    real_db: RealDb, at: Linked, clock: SettableClock, provider: CalDavProvider | None = None
) -> Result:
    provider = provider or CalDavProvider(clock=clock)
    return await sync_account(real_db.database, at.account_id, provider, clock)


async def told(real_db: RealDb, user_id: object) -> list[Notification]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(select(Notification).where(Notification.user_id == user_id))
        return list(found.all())


async def test_a_rewriting_server_causes_no_loop_and_no_notification(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.switches.rewrites_body = True
    at = await at_stub(real_db, caldav_egress, clock)
    await make(real_db, at, "Hier gemacht")
    first = await round_(real_db, at, clock)
    assert first.outcome == "synced" and first.counts["pushed"] == 1
    [member] = state.calendars[WORK].live().values()
    assert b"X-STUB-SEEN" in member.body  # stored in the server's own form
    puts = len(state.requests("PUT"))
    for _ in range(2):
        again = await round_(real_db, at, clock)
        assert again.outcome == "synced"
        assert again.counts["pushed"] == again.counts["pulled"] == 0
    assert len(state.requests("PUT")) == puts
    assert await conflicts(real_db) == [] and await told(real_db, at.user_id) == []
    [link] = await event_links(real_db, at.link_id)
    assert link.etag == member.etag
    assert {r.headers.get("authorization") for r in state.requests()} == {f"Basic {BASIC}"}


async def test_a_series_with_exceptions_is_one_resource_both_ways(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    at = await at_stub(real_db, caldav_egress, clock)
    state.put("remote-series.ics", resources.to_ics(series_with_an_exception(), now=NOW))  # type: ignore[arg-type]
    made = await make(real_db, at, "Hier", rrule="FREQ=DAILY;COUNT=3")
    await change(
        real_db, made, scope=Scope.THIS, occurrence="2026-11-25T10:00:00", title="Ausnahme"
    )
    result = await round_(real_db, at, clock)
    assert result.outcome == "synced"
    rows = [r for r in await rows_in(real_db, at.calendar_id) if r.deleted_at is None]
    pulled = [r for r in rows if r.title in ("Planung", "Verschoben")]
    assert sorted((r.title, r.series_id is None) for r in pulled) == [
        ("Planung", True),
        ("Verschoben", False),
    ]
    ours = [m for name, m in state.calendars[WORK].live().items() if name != "remote-series.ics"]
    [resource] = ours
    assert resource.body.count(b"BEGIN:VEVENT") == 2 and b"Ausnahme" in resource.body


async def test_a_lost_answer_on_put_makes_nothing_twice(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    class Losing(CalDavProvider):
        lost = False

        async def put(self, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
            stored = await super().put(*args, **kwargs)  # type: ignore[arg-type]
            if not self.lost:
                self.lost = True
                raise Unavailable("calendar_sync.timeout")  # the answer never came
            return stored

    state = caldav_egress.state
    at = await at_stub(real_db, caldav_egress, clock)
    await make(real_db, at, "Einmal")
    provider = Losing(clock=clock)
    assert (await round_(real_db, at, clock, provider)).outcome == "failed"
    clock.advance(timedelta(minutes=5))
    again = await round_(real_db, at, clock, provider)
    assert again.outcome == "synced"
    assert len(state.calendars[WORK].live()) == 1
    assert len(await masters(real_db, at.calendar_id)) == 1
    [link] = await event_links(real_db, at.link_id)
    assert link.state == "synced"


async def test_a_truncated_report_is_read_in_further_rounds(
    real_db: RealDb,
    fake: object,
    caldav_egress: CalDavStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(pull, "PAGES_PER_ROUND", 1)
    state = caldav_egress.state
    state.switches.truncates_report = 2
    for n in range(5):
        state.put(f"e{n}.ics", resources.to_ics(draft(f"T{n}", uid=f"u{n}"), now=NOW))
    at = await at_stub(real_db, caldav_egress, clock)
    seen = []
    for _ in range(3):
        await round_(real_db, at, clock)
        seen.append(len(await masters(real_db, at.calendar_id)))
    assert seen == [2, 4, 5]


async def test_her_address_set_says_whether_she_organises_an_event(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    from dataclasses import replace

    state = caldav_egress.state
    mine = replace(draft("Meins", uid="mine"), organiser="ANNA@example.com")
    theirs = replace(draft("Fremd", uid="theirs"), organiser="ben@example.org")
    state.put("mine.ics", resources.to_ics(mine, now=NOW))
    state.put("theirs.ics", resources.to_ics(theirs, now=NOW))
    at = await at_stub(real_db, caldav_egress, clock)
    await round_(real_db, at, clock)
    links = {
        link.remote_id: link.organiser_is_self for link in await event_links(real_db, at.link_id)
    }
    assert links == {"mine": True, "theirs": False}


async def test_passed_over_and_unreadable_members_are_counted_never_applied(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.switches.href_on_another_host = True
    state.put("good.ics", resources.to_ics(draft("Gut", uid="good"), now=NOW))
    state.put("bad.ics", b"BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n")
    at = await at_stub(real_db, caldav_egress, clock)
    result = await round_(real_db, at, clock)
    assert result.outcome == "synced"
    assert result.counts["href_on_another_host"] == 1
    assert result.counts["skipped_unreadable_remote"] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Gut"]
    assert "other.test" not in {r.host for r in state.requests()}


async def test_a_member_deleted_remotely_goes_here(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    state.put("a.ics", resources.to_ics(draft("Weg", uid="a"), now=NOW))
    at = await at_stub(real_db, caldav_egress, clock)
    await round_(real_db, at, clock)
    state.remove("a.ics")
    result = await round_(real_db, at, clock)
    assert result.counts["delete_local"] == 1
    async with real_db.database.session_factory() as session:
        left = await session.scalars(
            select(CalendarEvent).where(CalendarEvent.calendar_id == at.calendar_id)
        )
        assert list(left.all()) == []
