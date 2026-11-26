"""Review M10 task 6 (reminders): findings proven by failing tests.

- R6-1: a person's second reminder of one occurrence (60 and 10 minutes before) tells
  her nothing: the notification of the first is kept as it is (read stays read, no live
  note), though decision 7 renews a row on a further cause.
- R6-3: an event moved earlier after its reminder fired never reminds at its new time
  (`reminded_for` holds the old start), while one moved later reminds again.
- R6-4: the activity entry of an all-day event's reminder names the occurrence by the
  instant of its midnight in the calendar's zone, so its day is the day before for
  whoever reads it west of that zone (all-day days float: the same day everywhere).
- R6-6: every write of an event expands its occurrences once per reminder, not once.
"""

from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select, update

from app.modules.calendars import expansion, reminder_schedule
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import team
from tests.factories_reminders import FIRST, at, clock, fire_due, remind, reminded
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]


async def _patch(client: Any, event: dict[str, Any], **body: Any) -> None:
    version = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await client.patch(f"/api/events/{event['id']}", json={"version": version, **body})
    assert r.status_code == 200, r.text


async def test_a_second_reminder_of_the_same_occurrence_tells_her_again(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 60, 10)
    clock.set(FIRST - timedelta(minutes=60))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    await session.execute(  # she reads the first one
        update(Notification).where(Notification.user_id == t.reader.id).values(read_at=clock.now())
    )
    clock.set(FIRST - timedelta(minutes=10))
    assert sorted(f.outcome for f in await fire_due(session, clock)) == ["sent", "sent"]
    rows = await session.scalars(
        select(Notification)
        .where(
            Notification.user_id == t.reader.id,
            Notification.reason == NotificationReason.EVENT_REMINDER,
        )
        .execution_options(populate_existing=True)
    )
    assert any(row.read_at is None for row in rows.all())  # counted "sent", told nothing


async def test_an_event_moved_earlier_after_its_reminder_fired_reminds_at_the_new_time(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 30)
    clock.set(at("2026-11-23T08:30Z"))  # 30 minutes before 10:00 in Berlin
    await fire_due(session, clock)
    assert [r.occurs_at for r in await reminded(session, t.reader)] == [at("2026-11-23T09:00Z")]
    clock.set(at("2026-11-23T08:35Z"))
    await _patch(  # moved to the next day, an hour earlier in the day
        t.organiser_client,
        event,
        starts_at="2026-11-24T09:00:00+01:00",
        ends_at="2026-11-24T10:00:00+01:00",
    )
    await _patch(  # ... and back to today, half an hour before the first time
        t.organiser_client,
        event,
        starts_at="2026-11-23T09:50:00+01:00",
        ends_at="2026-11-23T10:50:00+01:00",
    )
    await fire_due(session, clock)  # 15 minutes ahead: her 30 minutes are due at once
    # the reminder of the old start was withdrawn with the move (re-check, RC6-2)
    assert [r.occurs_at for r in await reminded(session, t.reader)] == [at("2026-11-23T08:50Z")]


async def test_an_all_day_reminder_names_its_day_as_all_day_days_float(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(
        t.organiser_client,
        t.calendar["id"],
        starts_at=None,
        ends_at=None,
        time_zone=None,
        all_day=True,
        first_day="2026-11-24",
        last_day="2026-11-24",
    )
    await remind(t.reader_client, event["id"], 60)
    clock.set(at("2026-11-23T22:00Z"))  # an hour before midnight in Berlin
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    r = await t.reader_client.get("/api/activity", params={"limit": 100})
    [entry] = [e for e in r.json()["items"] if e["reason"] == "event_reminder"]
    shown = entry["calendar_event"]
    assert shown["all_day"] is True
    assert shown["starts_at"][:10] == "2026-11-24"  # the event's day, the same everywhere
    assert shown["occurs_at"][:10] == "2026-11-24"  # the occurrence's day likewise


async def test_a_write_expands_the_event_once_however_many_reminders_it_has(
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY")
    calls: list[int] = []
    plain = expansion.effective

    def counted(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        return plain(*args, **kwargs)

    monkeypatch.setattr(reminder_schedule, "effective", counted)
    await _patch(t.organiser_client, event, title="Eins")  # the organiser's default alone
    alone = len(calls)
    await remind(t.reader_client, event["id"], 10, 20, 30)
    await remind(t.writer_client, event["id"], 10, 20, 30)
    calls.clear()
    await _patch(t.organiser_client, event, title="Sieben")  # seven reminders, one series
    assert len(calls) == alone
