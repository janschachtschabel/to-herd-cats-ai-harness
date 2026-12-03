"""M10c-A-2: what `update_event` must be given (the version, an occurrence's recurrence
id) is named by the reading tools, so a run changes an event it did not make from
nothing but their output. M10c-A-5: attendees for one occurrence go onto that
occurrence."""

import re
import uuid
from dataclasses import replace
from typing import Any

from sqlalchemy import select

from app.modules.agents.run_models import StopReason
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent
from tests.factories_agent_calendar import ctx_in, event_in, invite_to
from tests.factories_agents import Bench
from tests.factories_calendar_writing import made_id, person, update
from tests.factories_spaces import MakeSpace
from tests.factories_tools import call
from tests.factories_writing import set_level
from tests.test_agent_calendar_writing import direct
from tests.test_review_m10c_a import SERIES


def _last_tool_text(body: dict[str, Any]) -> str:
    """What the last tool answered, as the model was given it."""
    tool = [m for m in body["messages"] if m.get("role") == "tool"]
    content = tool[-1]["content"]
    return content if isinstance(content, str) else str(content)


async def test_a_run_changes_one_occurrence_from_what_its_reading_tools_named(
    bench: Bench, make_space: MakeSpace
) -> None:
    t = await direct(bench, make_space, name="T")
    series = await event_in(bench, t.calendar, title="Runde", **SERIES)
    await set_level(bench, 3)
    named: dict[str, str] = {}

    def read(body: dict[str, Any]) -> dict[str, Any]:
        listed = _last_tool_text(body)
        line = next(line for line in listed.splitlines() if "2026-12-08 08:00" in line)
        found = re.search(r"event id=(\S+) occurrence=(\S+)", line)
        assert found, listed
        named["event_id"], named["occurrence"] = found.groups()
        return call("read_event", event_id=named["event_id"])

    def change(body: dict[str, Any]) -> dict[str, Any]:
        found = re.search(r"version: (\d+)", _last_tool_text(body))
        assert found, _last_tool_text(body)
        return call(
            "update_event",
            event_id=named["event_id"],
            version=int(found.group(1)),
            scope="this",
            occurrence=named["occurrence"],
            location="Raum 2",
        )

    bench.stub.state.replies.extend(
        [
            call(
                "list_events",
                start="2026-12-07T00:00:00Z",
                end="2026-12-10T00:00:00Z",
                time_zone="UTC",
            ),
            read,
            change,
            {"content": "Verlegt."},
        ]
    )
    await bench.say("Verlege die Runde am 8. Dezember in Raum 2")
    assert await bench.run_next() == StopReason.COMPLETED
    assert named == {"event_id": series, "occurrence": "2026-12-08T09:00:00"}
    stmt = (
        select(CalendarEvent)
        .where(CalendarEvent.series_id == uuid.UUID(series))
        .execution_options(populate_existing=True)
    )
    [override] = (await bench.session.scalars(stmt)).all()
    assert (override.location, override.title) == ("Raum 2", "Runde")
    assert override.recurrence_id is not None
    assert override.recurrence_id.isoformat() == "2026-12-08T09:00:00"


async def _invited(bench: Bench, event_id: object) -> set[uuid.UUID]:
    repo = AttendeeRepository(bench.session, bench.agent.org_id)
    return {row.principal_id for row in await repo.of_event(uuid.UUID(str(event_id)))}


async def _version(bench: Bench, event_id: object) -> int:
    row = await bench.session.get(CalendarEvent, uuid.UUID(str(event_id)), populate_existing=True)
    assert row is not None
    return row.version


async def _series_with_bob(bench: Bench, make_space: MakeSpace) -> tuple[str, Any]:
    t = await direct(bench, make_space, members=("alice", "bob", "carol"), name="T")
    series = await event_in(bench, t.calendar, title="Runde", **SERIES)
    await invite_to(bench, series, "alice", "bob")
    return series, replace(await ctx_in(bench), released=True)


async def test_attendees_for_one_occurrence_go_onto_its_new_override(
    bench: Bench, make_space: MakeSpace
) -> None:
    series, ctx = await _series_with_bob(bench, make_space)
    users = bench.people.users
    version = await _version(bench, series)
    one = "2026-12-08T09:00:00"
    done = await update(
        ctx, series, version, scope="this", occurrence=one, attendees=[person(users["carol"].id)]
    )
    override = made_id(done)
    assert override != uuid.UUID(series)
    assert await _invited(bench, override) == {users["carol"].id}
    assert await _invited(bench, series) == {users["bob"].id}
    # Again for that occurrence: it has its override now, which its own id names.
    again = await update(
        ctx, series, version, scope="this", occurrence=one, attendees=[person(users["bob"].id)]
    )
    assert again.failed and "event.occurrence_overridden" in again.text
    own = await _version(bench, override)
    by_own_id = await update(ctx, override, own, attendees=[person(users["bob"].id)])
    assert made_id(by_own_id) == override
    assert await _invited(bench, override) == {users["bob"].id}


async def test_attendees_for_the_following_occurrences_go_onto_the_part_split_off(
    bench: Bench, make_space: MakeSpace
) -> None:
    series, ctx = await _series_with_bob(bench, make_space)
    users = bench.people.users
    version = await _version(bench, series)
    done = await update(
        ctx,
        series,
        version,
        scope="following",
        occurrence="2026-12-09T09:00:00",
        attendees=[person(users["carol"].id)],
    )
    part = made_id(done)
    assert part != uuid.UUID(series)
    assert await _invited(bench, part) == {users["carol"].id}
    assert await _invited(bench, series) == {users["bob"].id}
