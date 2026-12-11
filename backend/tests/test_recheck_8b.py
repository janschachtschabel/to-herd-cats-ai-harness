"""Re-check of the fix wave of M10 task 8b (calendar subscriptions): each test proves
one finding of `.superpowers/sdd/m10/recheck-task-8.md` and fails until it is fixed."""

import asyncio
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars import importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical import reading
from app.modules.calendars.lease_repository import claim
from app.modules.calendars.models import Calendar
from app.modules.calendars.subscription_import import mirror
from app.modules.calendars.subscription_models import CalendarSubscription
from app.worker import calendar_fetch
from app.worker.calendar_fetch import CalendarFetch
from tests.factories import login
from tests.factories_fetch_loop import T0, Team, subscribed, team
from tests.factories_ical import ics, vevent
from tests.factories_subscriptions_api import Moderated, live_rows, mirrored, subscribe
from tests.real_db import RealDb, waiting_for_locks
from tests.support.clock import SettableClock
from tests.support.ics_stub import Answer, IcsStub

FILE = ics(vevent("eins@example.com", "SUMMARY:Eins"), vevent("zwei@example.com", "SUMMARY:Zwei"))


@pytest.fixture
async def at(real_db: RealDb, subscription_key: None, ics_egress: IcsStub) -> Team:
    return await team(real_db)


@pytest.mark.parametrize("change", ["time_zone", "archive"])
async def test_a_calendar_change_waits_for_a_running_write_and_never_deadlocks_with_it(
    real_db: RealDb,
    at: Team,
    ics_egress: IcsStub,
    make_real_client: Any,
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    """RC8b-1: the fix wave makes a calendar's new zone (R8b-7) and its archiving
    (R8b-3) lock the calendar row FOR UPDATE and then its subscription. The fetch
    loop's write locks the subscription (`held`) and then, with each event it inserts,
    the calendar row FOR KEY SHARE (the foreign key): the opposite order. A moderator's
    change that meets a running write is a deadlock; PostgreSQL ends one of the two."""
    clock = SettableClock(T0)
    ics_egress.state.serve("/a.ics", Answer(body=FILE))
    sub = await subscribed(real_db, at, ics_egress, "/a.ics", clock)
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    async with real_db.database.session_factory() as session:
        calendar = await session.get(Calendar, sub.calendar_id)
        assert calendar is not None
        version = calendar.version

    reached, go = asyncio.Event(), asyncio.Event()

    async def held_back(*args: Any) -> Any:
        reached.set()  # the subscription's row is locked, nothing written yet
        await go.wait()
        return await mirror(*args)

    monkeypatch.setattr(calendar_fetch, "mirror", held_back)
    loop = CalendarFetch(real_db.database, clock=clock, paused=lambda: False)
    one = asyncio.create_task(loop.one(sub.id, *await _claimed(real_db, clock)))
    await asyncio.wait_for(reached.wait(), timeout=10)
    url = f"/api/calendars/{sub.calendar_id}"
    if change == "time_zone":
        request = owner.patch(url, json={"time_zone": "America/New_York", "version": version})
    else:
        request = owner.delete(url, params={"version": version})
    changing = asyncio.create_task(request)
    await waiting_for_locks(real_db, 1)  # the change holds the calendar, waits for the row
    go.set()
    answer, outcome = await asyncio.gather(changing, one)
    assert answer.status_code in (200, 204), answer.text  # it waited for the write
    assert outcome == "fetched"
    async with real_db.database.session_factory() as session:
        titles = await session.scalars(
            select(CalendarEvent.title).where(CalendarEvent.calendar_id == sub.calendar_id)
        )
        # archiving empties the calendar after the write it waited for (M10c-C-2)
        assert sorted(titles) == (["Eins", "Zwei"] if change == "time_zone" else [])


async def _claimed(real_db: RealDb, clock: SettableClock) -> Any:
    async with real_db.database.session_factory() as session, session.begin():
        [(_, until, version)] = await claim(
            session,
            CalendarSubscription,
            now=clock.now(),
            lease=calendar_fetch.LEASE,
            limit=1,
        )
    return until, version


def test_occurrences_left_out_without_their_series_name_their_uid() -> None:
    """RC8b-2: `Parsed.left_out` names "every group read from the file but left out
    whole". A group of occurrences without their series whose every part is skipped
    yields no draft and is not named, so the mirror takes its UID for gone and deletes
    the stored series the file still speaks of."""
    lone = vevent(
        "reihe@example.com",
        "SUMMARY:Nur dieser",
        "RECURRENCE-ID;RANGE=THISANDFUTURE:20261123T090000Z",
        start="20261123T100000",
    )
    parsed = reading.parse(ics(lone), default_zone="Europe/Berlin", limit=100)
    assert parsed.events == []
    assert parsed.problems["ical.override_unsupported"] == 1
    assert "reihe@example.com" in parsed.left_out or parsed.uid_unknown


async def test_a_file_with_many_events_beyond_the_limit_is_still_mirrored(
    moderated: Moderated, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RC8b-3: every event beyond `MAX_EVENTS` is named in `Parsed.left_out`, and the
    mirror sends all of them as one bind parameter each (`uid NOT IN (...)`). A file
    within `HERD_CALENDAR_IMPORT_MAX_BYTES` (5 MiB) holds far more than the 32,767
    parameters one statement takes, so the write fails (`subscription.error`) on every
    fetch and the fifth pauses the subscription; before the fix such a file was
    mirrored up to the limit."""
    monkeypatch.setattr(importing, "MAX_EVENTS", 3)  # the test's file stays small to write
    made = await subscribe(moderated.client, moderated.space.id)
    events = "".join(
        f"BEGIN:VEVENT\r\nUID:{n}\r\nDTSTART:20261123T100000Z\r\nEND:VEVENT\r\n"
        for n in range(33_000)
    )
    data = ics(events)
    assert len(data) < 5 * 1024 * 1024
    done = await mirrored(session, made["id"], data)
    assert done.result.created == 3
    assert len(await live_rows(session, made["calendar_id"])) == 3


async def test_a_broken_line_in_an_event_whose_uid_is_known_does_not_stop_the_mirror(
    moderated: Moderated, session: AsyncSession
) -> None:
    """RC8b-4: `ical.line_unreadable` counts as "a UID may be unknown", though the
    line sits in an event that was read and whose UID is known (a broken UID line is
    `ical.uid_missing` on its own). A file with one such line (a description with a
    raw line break, say) never loses what its publisher deletes."""
    made = await subscribe(moderated.client, moderated.space.id)
    a = vevent("a@example.com", "SUMMARY:A", start="20261123T090000")
    b = vevent("b@example.com", "SUMMARY:B", start="20261125T100000")
    await mirrored(session, made["id"], ics(a, b))
    odd = vevent("a@example.com", "SUMMARY:A", "a line without a name", start="20261123T090000")
    again = await mirrored(session, made["id"], ics(odd))
    assert reading.parse(ics(odd), default_zone="Europe/Berlin", limit=10).problems == {
        "ical.line_unreadable": 1
    }
    assert [row.uid for row in await live_rows(session, made["calendar_id"])] == ["a@example.com"]
    assert again.removed == 1
