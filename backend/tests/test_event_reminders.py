"""Reminders (plan M10 task 6, decision 8): set per person and event row, at most three,
0 to 40,320 minutes before; ten minutes for the organiser of a new event and for whoever
accepts (none for all-day events); setting names the event's version read (409) and
leaves it as it is; a moved event moves its reminder; a reminder fires only for
someone who still sees the event (else it goes); one whose occurrence is over is
skipped and counted; declining removes one's reminders."""

from datetime import timedelta
from typing import Any

from sqlalchemy import delete

from app.core.metrics import REGISTRY
from app.modules.spaces.models import SpaceMember
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import answer, invite, person, team
from tests.factories_reminders import (
    FIRST,
    at,
    clock,
    event_reminder,
    fire_due,
    my_reminders,
    put_reminders,
    remind,
    reminded,
)
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]


def _counted(outcome: str) -> float:
    found = REGISTRY.get_sample_value("herd_calendar_reminders_total", {"outcome": outcome})
    return found or 0.0


async def _move(client: Any, event: dict[str, Any], start: str, end: str) -> dict[str, Any]:
    version = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await client.patch(
        f"/api/events/{event['id']}",
        json={"version": version, "starts_at": start, "ends_at": end},
    )
    assert r.status_code == 200, r.text
    moved: dict[str, Any] = r.json()["event"]
    return moved


async def test_a_new_event_reminds_its_organiser_ten_minutes_before(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    all_day = await new_event(
        t.organiser_client,
        t.calendar["id"],
        starts_at=None,
        ends_at=None,
        time_zone=None,
        all_day=True,
        first_day="2026-11-24",
        last_day="2026-11-24",
    )
    assert await my_reminders(t.organiser_client, event["id"]) == [10]
    assert await my_reminders(t.organiser_client, all_day["id"]) == []
    assert await my_reminders(t.reader_client, event["id"]) == []
    clock.set(FIRST - timedelta(minutes=11))
    assert await fire_due(session, clock) == []
    clock.set(FIRST - timedelta(minutes=10))
    [fired] = await fire_due(session, clock)
    assert fired.outcome == "sent"
    assert await reminded(session, t.organiser) == [event_reminder(event, "2026-11-23T09:00Z")]
    assert await fire_due(session, clock) == []  # once


async def test_accepting_adds_the_default_reminder(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await invite(
        t.organiser_client,
        await new_event(t.organiser_client, t.calendar["id"]),
        person(t.outsider),
        person(t.reader),
    )
    assert await my_reminders(t.outsider_client, event["id"]) == []
    assert (await answer(t.outsider_client, event["id"], "accepted")).status_code == 200
    assert await my_reminders(t.outsider_client, event["id"]) == [10]
    await remind(t.reader_client, event["id"], 30, 5)
    assert (await answer(t.reader_client, event["id"], "accepted")).status_code == 200
    assert await my_reminders(t.reader_client, event["id"]) == [5, 30]  # hers stay


async def test_setting_reminders_checks_its_bounds_and_the_sight(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    for minutes in ([1, 2, 3, 4], [-1], [40_321], [5, 5]):
        r = await put_reminders(t.reader_client, event["id"], minutes)
        assert r.status_code == 422, (minutes, r.text)
    await remind(t.reader_client, event["id"], 0, 40_320, 15)
    hidden = await put_reminders(t.outsider_client, event["id"], [10], version=1)
    assert hidden.status_code == 404
    assert hidden.json()["error"]["code"] == "event.not_found"
    assert (await t.outsider_client.get(f"/api/events/{event['id']}/reminders")).status_code == 404


async def test_setting_reminders_with_a_stale_version_answers_409(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await _move(t.organiser_client, event, "2026-11-23T12:00:00+01:00", "2026-11-23T13:00:00+01:00")
    r = await put_reminders(t.reader_client, event["id"], [10], version=event["version"])
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "event.version_conflict"
    assert await my_reminders(t.reader_client, event["id"]) == []


async def test_reminders_do_not_change_the_events_version(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 15)
    await remind(t.organiser_client, event["id"])
    read = (await t.organiser_client.get(f"/api/events/{event['id']}")).json()
    assert read["version"] == event["version"]
    assert await my_reminders(t.organiser_client, event["id"]) == []


async def test_a_moved_event_moves_its_reminder(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 30)
    await _move(t.organiser_client, event, "2026-11-23T12:00:00+01:00", "2026-11-23T13:00:00+01:00")
    clock.set(at("2026-11-23T08:30Z"))
    assert await fire_due(session, clock) == []
    clock.set(at("2026-11-23T10:30Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]  # hers, 30 before
    clock.set(at("2026-11-23T10:50Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]  # his default
    assert await reminded(session, t.reader) == [event_reminder(event, "2026-11-23T11:00Z")]
    assert await reminded(session, t.organiser) == [event_reminder(event, "2026-11-23T11:00Z")]


async def test_a_reminder_fires_only_for_someone_who_still_sees_the_event(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await invite(
        t.organiser_client,
        await new_event(t.organiser_client, t.calendar["id"]),
        person(t.outsider),
    )
    await remind(t.outsider_client, event["id"], 10)
    await remind(t.reader_client, event["id"], 10)
    await invite(t.organiser_client, event)  # the outsider is uninvited
    await session.execute(
        delete(SpaceMember).where(
            SpaceMember.space_id == t.space.id, SpaceMember.member_id == t.reader.id
        )
    )
    clock.set(FIRST - timedelta(minutes=10))
    outcomes = sorted(f.outcome for f in await fire_due(session, clock))
    assert outcomes == ["gone", "gone", "sent"]  # the organiser's own default is sent
    assert await reminded(session, t.outsider) == []
    assert await reminded(session, t.reader) == []
    assert await my_reminders(t.organiser_client, event["id"]) == [10]
    await invite(t.organiser_client, event, person(t.outsider))  # invited again
    assert await my_reminders(t.outsider_client, event["id"]) == []  # deleted, not paused


async def test_a_reminder_for_a_past_occurrence_is_skipped_and_counted(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    series = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=3")
    skipped = _counted("past")
    clock.set(at("2026-11-30T12:00Z"))  # an outage: two occurrences are over
    [fired] = await fire_due(session, clock)
    assert fired.outcome == "past"
    assert _counted("past") == skipped  # counted after the commit, by the due loop
    assert await reminded(session, t.organiser) == []
    clock.set(at("2026-12-07T08:50Z"))
    [fired] = await fire_due(session, clock)
    assert fired.outcome == "sent"
    assert await reminded(session, t.organiser) == [event_reminder(series, "2026-12-07T09:00Z")]


async def test_declining_removes_my_reminders(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await invite(
        t.organiser_client,
        await new_event(t.organiser_client, t.calendar["id"]),
        person(t.outsider),
    )
    assert (await answer(t.outsider_client, event["id"], "accepted")).status_code == 200
    await remind(t.outsider_client, event["id"], 10, 60)
    assert (await answer(t.outsider_client, event["id"], "declined")).status_code == 200
    assert await my_reminders(t.outsider_client, event["id"]) == []
    clock.set(FIRST)
    await fire_due(session, clock)
    assert await reminded(session, t.outsider) == []
