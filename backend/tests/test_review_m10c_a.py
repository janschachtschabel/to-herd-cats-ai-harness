"""M10c module review, area A (agents' calendar work, tasks 18 to 20): proofs of the
findings in `.superpowers/sdd/m10/review-m10c-m10cra.md`. Each test states the rule and
fails on 7f7bb27."""

import re
import uuid
from dataclasses import replace

import pytest

from app.core.access import visible_space_ids
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import past_runs
from app.modules.agents.toolbox.calendar_reading import ListEventsArgs, list_events
from app.modules.ai.models import AiPolicy
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent
from app.modules.spaces.models import SpaceKind
from tests.factories_agent_calendar import (
    WEEK,
    ctx_in,
    event_in,
    invite_to,
    own_event,
    read_event,
    team,
)
from tests.factories_agents import Bench
from tests.factories_calendar_writing import create, made_id, person, update
from tests.factories_external import call
from tests.factories_spaces import MakeSpace
from tests.factories_tools import tool_context
from tests.test_agent_calendar_writing import direct

SERIES = {
    "starts_at": "2026-12-07T09:00:00+01:00",
    "ends_at": "2026-12-07T10:00:00+01:00",
    "time_zone": "Europe/Berlin",
    "rrule": "FREQ=DAILY;COUNT=5",
}


async def _row(bench: Bench, event_id: object) -> CalendarEvent:
    found = await bench.session.get(CalendarEvent, uuid.UUID(str(event_id)), populate_existing=True)
    assert found is not None
    return found


async def _held_back_series(bench: Bench, make_space: MakeSpace) -> uuid.UUID:
    """A series in team T a run wrote after reading a space whose policy keeps content
    inside: `copy_out` false (I18)."""
    await bench.locate("local")
    inside = await team(bench, make_space, kind=SpaceKind.OPEN, name="Intern")
    inside.space.ai_policy = AiPolicy.RESTRICTED
    inside.space.allowed_locations = ["local"]
    t = await direct(bench, make_space, name="T")
    secret = await event_in(bench, inside.calendar, title="Vertraulich")
    first = replace(await ctx_in(bench), released=True)
    assert "Vertraulich" in (await read_event(first, secret)).text
    made = await create(first, t.calendar["id"], title="Vertraulich, Folge", **SERIES)
    event_id = made_id(made)
    assert (await _row(bench, event_id)).copy_out is False
    return event_id


@pytest.mark.parametrize("scope", ["this", "following"])
async def test_a1_a_later_runs_new_row_of_a_held_back_series_is_held_back_too(
    bench: Bench, make_space: MakeSpace, scope: str
) -> None:
    """I18, ruling R19-1: a run's write only ever lowers `copy_out`; only a person's
    change frees a row. A later run (which read only the event) changes one occurrence,
    or the rest of the series: the override, or the part split off, is a new row that
    holds the first run's content, so it is held back like the series it came from."""
    event_id = await _held_back_series(bench, make_space)
    later = replace(await ctx_in(bench), released=True)  # another run: it read nothing
    assert "Vertraulich, Folge" in (await read_event(later, event_id)).text
    version = (await _row(bench, event_id)).version
    changed = await update(
        later, event_id, version, scope=scope, occurrence="2026-12-09T09:00:00", busy=False
    )
    assert not changed.failed, changed.text
    made = made_id(changed)
    assert made != event_id  # the override, or the part split off
    row = await _row(bench, made)
    assert row.title == "Vertraulich, Folge"  # the first run's content
    assert (await _row(bench, event_id)).copy_out is False
    assert row.copy_out is False


async def test_a2_read_event_names_the_version_update_event_must_be_given(
    bench: Bench, make_space: MakeSpace
) -> None:
    """`update_event` and `invite_external` take the event "at the version you read
    (read_event)", and a stale one answers "read it again". So `read_event` names the
    version; else a run changes only what it made itself, or guesses."""
    t = await direct(bench, make_space, name="T")
    series = await event_in(bench, t.calendar, title="Runde", **SERIES)
    row = await _row(bench, series)
    row.version = 7  # a version no reader would guess
    await bench.session.flush()
    read = (await read_event(await ctx_in(bench), series)).text
    assert "Runde" in read
    assert re.search(r"version\W{0,3}7\b", read), read


async def test_a2_list_events_names_the_recurrence_id_update_event_must_be_given(
    bench: Bench, make_space: MakeSpace
) -> None:
    """For one occurrence of a series `update_event` takes "the occurrence's recurrence
    id, as list_events names it": the wall time in the series' zone, whatever zone the
    list is shown in."""
    t = await direct(bench, make_space, name="T")
    await event_in(bench, t.calendar, title="Runde", **SERIES)
    args = ListEventsArgs.model_validate(
        {"start": "2026-12-07T00:00:00Z", "end": "2026-12-09T00:00:00Z", "time_zone": "UTC"}
    )
    listed = (await list_events(await ctx_in(bench), args)).text
    assert "Runde" in listed
    assert "2026-12-08T09:00:00" in listed, listed  # the second occurrence's recurrence id


async def test_a3_words_of_a_run_that_called_a_tool_are_found_without_a_readable_space(
    bench: Bench,
) -> None:
    """`search_past_runs` finds the model's words of an earlier run while every space
    that run read is readable. A run that read no space (her own calendar: `spaces`
    empty) read nothing unreadable, also when the current run reads no space at all
    (an agent without a team): its words are found, as those of a run without any
    tool call are."""
    await bench.locate("local")
    await own_event(bench, title="Zahnarzt")
    bench.stub.state.replies.extend(
        [call("list_events", start=WEEK[0], end=WEEK[1]), {"content": "The word is Okapi77."}]
    )
    await bench.say("What is the word?")
    assert await bench.run_next() == StopReason.COMPLETED
    ctx = await tool_context(bench)
    seen = (await bench.session.scalars(visible_space_ids(ctx.actor))).all()
    assert not seen  # the run's actor reads no space
    result = await past_runs.search_past_runs(ctx, past_runs.SearchPastRunsArgs(query="Okapi77"))
    assert "Okapi77" in result.text, result.text


async def test_a4_an_occurrence_changed_alone_keeps_its_series_ai_mark(
    bench: Bench, make_space: MakeSpace
) -> None:
    """ "Every event a run makes carries the AI mark" (`EventOut.by_agent`). An
    occurrence a person moves is still the run's event (its title and text are the
    run's): the override shows the mark its series shows."""
    t = await direct(bench, make_space, name="T")
    ctx = replace(await ctx_in(bench), released=True)
    event_id = made_id(await create(ctx, t.calendar["id"], title="Vom Agenten", **SERIES))
    alice = bench.people.alice
    shown = (await alice.get(f"/api/events/{event_id}")).json()
    assert shown["by_agent"] is True
    r = await alice.patch(
        f"/api/events/{event_id}",
        params={"scope": "this", "occurrence": "2026-12-08T09:00:00"},
        json={"version": shown["version"], "location": "Raum 2"},
    )
    assert r.status_code == 200, r.text
    override = r.json()["event"]
    assert override["id"] != str(event_id) and override["title"] == "Vom Agenten"
    assert override["by_agent"] is True


async def test_a5_attendees_for_one_occurrence_never_replace_the_whole_series(
    bench: Bench, make_space: MakeSpace
) -> None:
    """`update_event` with `scope=this`, an occurrence and `attendees` alone names one
    occurrence (what the person releases too). The series' own list stays as it is:
    the call writes that occurrence's list, or it is refused; it never replaces the
    attendees of every occurrence."""
    t = await direct(bench, make_space, members=("alice", "bob", "carol"), name="T")
    series = await event_in(bench, t.calendar, title="Runde", **SERIES)
    await invite_to(bench, series, "alice", "bob")
    users = bench.people.users
    ctx = replace(await ctx_in(bench), released=True)
    version = (await _row(bench, series)).version
    await update(
        ctx,
        series,
        version,
        scope="this",
        occurrence="2026-12-08T09:00:00",
        attendees=[person(users["carol"].id)],
    )
    repo = AttendeeRepository(bench.session, users["alice"].org_id)
    invited = {row.principal_id for row in await repo.of_event(uuid.UUID(series))}
    assert invited == {users["bob"].id}
