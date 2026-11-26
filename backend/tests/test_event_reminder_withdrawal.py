"""A reminded occurrence that moves takes its reminder notification along (re-check M10
task 6, RC6-2): the notification of its old start is withdrawn (`activity.changed` to
the person, ids only) and the occurrence reminds again at its new one. A row that
takes the occurrence over (an override, a split part) takes its notification along:
at the same start it stays and names that row; a cancelled or deleted event keeps it
(it shows as cancelled).
A calendar's new zone moves an all-day day that reminded already without reminding
again (RC6-1)."""

from datetime import timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select

from app.core.outbox import EventOutbox
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import Team, team
from tests.factories_reminders import FIRST, at, clock, event_reminder, fire_due, remind, reminded
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]

SECOND = "2026-11-30T10:00:00"  # the series' second Monday, its wall time in Berlin
SECOND_AT = at("2026-11-30T09:00Z")


async def _version(client: AsyncClient, event: dict[str, Any]) -> int:
    version: int = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    return version


async def _change(
    client: AsyncClient, event: dict[str, Any], params: dict[str, str], **body: Any
) -> dict[str, Any]:
    r = await client.patch(
        f"/api/events/{event['id']}",
        params=params,
        json={"version": await _version(client, event), **body},
    )
    assert r.status_code == 200, r.text
    changed: dict[str, Any] = r.json()["event"]
    return changed


async def _series_reminded_twice(t: Team, session: Any, clock: SettableClock) -> dict[str, Any]:
    """A weekly series whose second occurrence reminded its organiser (10 minutes; the
    first one is skipped as past)."""
    series = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=4")
    clock.set(SECOND_AT - timedelta(minutes=9))
    assert [f.outcome for f in await fire_due(session, clock)] == ["past", "sent"]
    return series


async def _withdrawals(session: Any, user_id: object) -> int:
    stmt = select(EventOutbox).where(EventOutbox.type == "activity.changed")
    rows = (await session.scalars(stmt)).all()
    assert all(row.payload == {"user_id": str(user_id)} for row in rows)  # ids only
    return len(rows)


async def test_a_moved_event_withdraws_the_reminder_of_its_old_start_once(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    clock.set(FIRST - timedelta(minutes=9))
    await fire_due(session, clock)
    await _change(
        t.organiser_client,
        event,
        {},
        starts_at="2026-11-23T10:30:00+01:00",
        ends_at="2026-11-23T11:30:00+01:00",
    )
    assert await reminded(session, t.organiser) == []
    assert await _withdrawals(session, t.organiser.id) == 1


async def test_an_override_moving_a_reminded_occurrence_withdraws_the_series_reminder(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series_reminded_twice(t, session, clock)
    moved = await _change(
        t.organiser_client,
        series,
        {"scope": "this", "occurrence": SECOND},
        starts_at="2026-11-30T10:20:00+01:00",
        ends_at="2026-11-30T11:20:00+01:00",
    )
    assert await reminded(session, t.organiser) == []
    clock.set(at("2026-11-30T09:11Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [event_reminder(moved, "2026-11-30T09:20Z")]


async def test_a_title_only_override_keeps_the_reminder_and_a_later_move_withdraws_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series_reminded_twice(t, session, clock)
    override = await _change(
        t.organiser_client, series, {"scope": "this", "occurrence": SECOND}, title="Zwei"
    )
    assert await reminded(session, t.organiser) == [event_reminder(override, "2026-11-30T09:00Z")]
    assert await fire_due(session, clock) == []
    await _change(
        t.organiser_client,
        override,
        {},
        starts_at="2026-11-30T10:20:00+01:00",
        ends_at="2026-11-30T11:20:00+01:00",
    )
    assert await reminded(session, t.organiser) == []
    clock.set(at("2026-11-30T09:11Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [event_reminder(override, "2026-11-30T09:20Z")]


async def test_a_title_only_split_keeps_the_reminder_and_a_moving_one_withdraws_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series_reminded_twice(t, session, clock)
    new = await _change(
        t.organiser_client, series, {"scope": "following", "occurrence": SECOND}, title="Neu"
    )
    assert new["id"] != series["id"]
    assert await reminded(session, t.organiser) == [event_reminder(new, "2026-11-30T09:00Z")]
    assert await fire_due(session, clock) == []
    other = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=4")
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]  # its second
    moved = await _change(
        t.organiser_client,
        other,
        {"scope": "following", "occurrence": SECOND},
        starts_at="2026-11-30T10:20:00+01:00",
        ends_at="2026-11-30T11:20:00+01:00",
    )
    assert await reminded(session, t.organiser) == [event_reminder(new, "2026-11-30T09:00Z")]
    clock.set(at("2026-11-30T09:11Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [
        event_reminder(new, "2026-11-30T09:00Z"),
        event_reminder(moved, "2026-11-30T09:20Z"),
    ]


async def test_a_cancelled_event_keeps_its_reminder(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    clock.set(FIRST - timedelta(minutes=9))
    await fire_due(session, clock)
    await _change(t.organiser_client, event, {}, status="cancelled")
    assert await reminded(session, t.organiser) == [event_reminder(event, "2026-11-23T09:00Z")]
    assert await _withdrawals(session, t.organiser.id) == 0


async def test_a_new_zone_moves_an_all_day_day_that_reminded_without_reminding_again(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)  # the calendar: Europe/Berlin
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
    clock.set(at("2026-11-23T22:00Z"))  # 60 minutes before the day in Berlin
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    r = await t.organiser_client.patch(
        f"/api/calendars/{t.calendar['id']}",
        json={"time_zone": "America/New_York", "version": t.calendar["version"]},
    )
    assert r.status_code == 200, r.text
    for hour in range(36):
        clock.set(at("2026-11-23T22:30Z") + timedelta(hours=hour))
        assert await fire_due(session, clock) == []
    assert await reminded(session, t.reader) == [event_reminder(event, "2026-11-24T00:00Z")]
