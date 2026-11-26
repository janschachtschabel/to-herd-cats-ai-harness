"""Reminders of a series (plan M10 task 6, decision 8, I6): they hang on the series and
fire for each effective occurrence in turn: a moved occurrence (an override, which
takes a copy of the series' reminders) reminds once, at its new time; a deleted one
does not remind; the part a split makes takes them along; a reminder set on a series
reaches the overrides that held the same reminders; a notification per occurrence."""

from datetime import timedelta
from typing import Any

from httpx import AsyncClient

from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import Team, team
from tests.factories_reminders import (
    FIRST,
    at,
    clock,
    event_reminder,
    fire_due,
    my_reminders,
    remind,
    reminded,
)
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]

SECOND = "2026-11-30T10:00:00"  # the series' second Monday, its wall time in Berlin
THIRD = "2026-12-07T10:00:00"


async def _series(t: Team, count: int = 4) -> dict[str, Any]:
    return await new_event(
        t.organiser_client, t.calendar["id"], title="Jour fixe", rrule=f"FREQ=WEEKLY;COUNT={count}"
    )


async def _change(
    client: AsyncClient, event: dict[str, Any], scope: str, occurrence: str, **body: Any
) -> dict[str, Any]:
    version = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await client.patch(
        f"/api/events/{event['id']}",
        params={"scope": scope, "occurrence": occurrence},
        json={"version": version, **body},
    )
    assert r.status_code == 200, r.text
    changed: dict[str, Any] = r.json()["event"]
    return changed


async def test_a_series_reminds_for_each_occurrence_in_turn(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series(t, count=3)
    for week in range(3):
        start = FIRST + timedelta(weeks=week)
        clock.set(start - timedelta(minutes=11))
        assert await fire_due(session, clock) == []
        clock.set(start - timedelta(minutes=9))
        assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    clock.set(FIRST + timedelta(weeks=5))
    assert await fire_due(session, clock) == []
    assert await reminded(session, t.organiser) == [
        event_reminder(series, "2026-11-23T09:00Z"),
        event_reminder(series, "2026-11-30T09:00Z"),
        event_reminder(series, "2026-12-07T09:00Z"),
    ]


async def test_a_moved_occurrence_reminds_once_at_its_new_time(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series(t)
    moved = await _change(
        t.organiser_client,
        series,
        "this",
        SECOND,
        starts_at="2026-11-30T15:00:00+01:00",
        ends_at="2026-11-30T16:00:00+01:00",
    )
    assert await my_reminders(t.organiser_client, moved["id"]) == [10]  # copied
    clock.set(at("2026-11-23T08:50Z"))
    await fire_due(session, clock)
    clock.set(at("2026-11-30T08:55Z"))
    assert await fire_due(session, clock) == []  # not at the old time
    clock.set(at("2026-11-30T13:50Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    clock.set(at("2026-12-07T08:50Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [
        event_reminder(series, "2026-11-23T09:00Z"),
        event_reminder(moved, "2026-11-30T14:00Z"),
        event_reminder(series, "2026-12-07T09:00Z"),
    ]


async def test_a_deleted_occurrence_does_not_remind(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series(t)
    clock.set(at("2026-11-23T08:50Z"))
    await fire_due(session, clock)  # the first one, so the second is up next
    version = (await t.organiser_client.get(f"/api/events/{series['id']}")).json()["version"]
    r = await t.organiser_client.delete(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": SECOND, "version": version},
    )
    assert r.status_code == 204, r.text
    clock.set(at("2026-11-30T08:55Z"))
    assert await fire_due(session, clock) == []
    clock.set(at("2026-12-07T08:55Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert [r.occurs_at for r in await reminded(session, t.organiser)] == [
        at("2026-11-23T09:00Z"),
        at("2026-12-07T09:00Z"),
    ]


async def test_a_split_carries_reminders(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series(t)
    await remind(t.reader_client, series["id"], 15)
    new = await _change(t.organiser_client, series, "following", THIRD, title="Neu")
    assert new["id"] != series["id"]
    assert await my_reminders(t.reader_client, new["id"]) == [15]
    assert await my_reminders(t.organiser_client, new["id"]) == [10]
    clock.set(at("2026-12-07T08:45Z"))  # the old part's are over: skipped
    assert sorted(f.outcome for f in await fire_due(session, clock)) == ["past", "past", "sent"]
    assert await reminded(session, t.reader) == [event_reminder(new, "2026-12-07T09:00Z")]


async def test_a_reminder_set_on_a_series_reaches_overrides_that_followed_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await _series(t)
    await remind(t.reader_client, series["id"], 15)
    second = await _change(t.organiser_client, series, "this", SECOND, title="Zwei")
    third = await _change(t.organiser_client, series, "this", THIRD, title="Drei")
    await remind(t.reader_client, third["id"], 60)
    await remind(t.reader_client, series["id"], 5)
    assert await my_reminders(t.reader_client, second["id"]) == [5]  # followed the series
    assert await my_reminders(t.reader_client, third["id"]) == [60]  # her own stays


async def test_a_series_moved_to_another_day_reminds_on_the_days_its_rule_moved_to(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    """A change that moves the start and names no rule moves the rule along (task 11,
    `rule_move`); its reminders follow through the write's announcement (task 6)."""
    t = await team(make_client, make_user, make_space)
    series = await new_event(
        t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=3;BYDAY=MO"
    )
    version = (await t.organiser_client.get(f"/api/events/{series['id']}")).json()["version"]
    r = await t.organiser_client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "all"},
        json={
            "version": version,
            "starts_at": "2026-11-24T10:00:00+01:00",
            "ends_at": "2026-11-24T11:00:00+01:00",
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["event"]["rrule"] == "FREQ=WEEKLY;COUNT=3;BYDAY=TU"
    clock.set(at("2026-11-23T08:55Z"))  # the old Monday: nothing
    assert await fire_due(session, clock) == []
    for day in ("2026-11-24", "2026-12-01", "2026-12-08"):
        clock.set(at(f"{day}T08:55Z"))
        assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [
        event_reminder(series, f"{day}T09:00Z")
        for day in ("2026-11-24", "2026-12-01", "2026-12-08")
    ]
