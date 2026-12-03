"""Review of M10 task 19 (agents propose and write events): proofs of the findings in
`.superpowers/sdd/m10/review-task-19.md`. Each test states the rule and fails on
bb226b7."""

import uuid
from dataclasses import replace
from typing import Any

from app.core.permissions import SystemRole
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.ai.models import AiPolicy
from app.modules.calendars.event_models import CalendarEvent
from app.modules.spaces.models import SpaceKind
from tests.factories_agent_calendar import ctx_in, event_in, invite_to, read_event, team
from tests.factories_agents import Bench
from tests.factories_calendar import new_event
from tests.factories_calendar_writing import create, made_id, update
from tests.factories_spaces import MakeSpace
from tests.test_agent_calendar_writing import direct
from tests.test_run_scope_places import channel_in

SERIES = {
    "starts_at": "2026-12-07T09:00:00+01:00",
    "ends_at": "2026-12-07T10:00:00+01:00",
    "time_zone": "Europe/Berlin",
    "rrule": "FREQ=DAILY;COUNT=3",
}


async def _row(bench: Bench, event_id: object) -> CalendarEvent:
    found = await bench.session.get(CalendarEvent, uuid.UUID(str(event_id)), populate_existing=True)
    assert found is not None
    return found


async def _override(bench: Bench, series: dict[str, Any], who: str = "alice") -> dict[str, Any]:
    """The series' second occurrence with a place of its own (its title stays the
    series')."""
    client = getattr(bench.people, who)
    r = await client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-12-08T09:00:00"},
        json={"version": series["version"], "location": "Raum 2"},
    )
    assert r.status_code == 200, r.text
    made: dict[str, Any] = r.json()["event"]
    assert made["id"] != series["id"]
    return made


async def test_r19_1_a_later_run_never_frees_what_a_restricted_run_wrote(
    bench: Bench, make_space: MakeSpace
) -> None:
    """I18: an event a run wrote after reading a space whose policy keeps content
    inside is not copied out "until a person changes it". A later run's change (which
    read only the event's own space) is no person's: `copy_out` stays false."""
    await bench.locate("local")
    inside = await team(bench, make_space, kind=SpaceKind.OPEN, name="Intern")
    inside.space.ai_policy = AiPolicy.RESTRICTED
    inside.space.allowed_locations = ["local"]
    t = await direct(bench, make_space, name="T")
    secret = await event_in(bench, inside.calendar, title="Vertraulich")
    first = replace(await ctx_in(bench), released=True)
    assert "Vertraulich" in (await read_event(first, secret)).text
    event_id = made_id(await create(first, t.calendar["id"], title="Vertraulich, Folge"))
    assert (await _row(bench, event_id)).copy_out is False
    later = replace(await ctx_in(bench), released=True)  # another run: it read nothing
    assert "Vertraulich, Folge" in (await read_event(later, event_id)).text
    changed = await update(later, event_id, (await _row(bench, event_id)).version, busy=False)
    assert not changed.failed, changed.text
    row = await _row(bench, event_id)
    assert row.title == "Vertraulich, Folge"  # the first run's content is still there
    assert row.copy_out is False


async def test_r19_2_her_event_in_a_team_calendar_takes_nothing_its_organiser_may_not_read(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Bob's private event in a team's calendar, Alice attends: "her own" for the tool.
    A run that read a space Bob is no member of writes nothing into it: Bob (its
    organiser) reads title and text. The leak rule is no matter of her release."""
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    other = await direct(bench, make_space, members=("alice",), name="Other")
    secret = await event_in(bench, other.calendar, title="Fusion")
    bobs = await event_in(bench, s.calendar, who="bob", title="Privat", visibility="private")
    await invite_to(bench, bobs, "bob", "alice")
    ctx = replace(await ctx_in(bench), released=True)  # alone with Alice, released
    assert "Fusion" in (await read_event(ctx, secret)).text
    assert other.space.id in ctx.reads.spaces
    version = (await _row(bench, bobs)).version
    result = await update(ctx, bobs, version, title="Fusion am Montag")
    assert (await _row(bench, bobs)).title == "Privat"
    assert result.failed and result.text == LEAKS


async def test_r19_3_a_change_of_the_whole_series_counts_the_people_of_its_overrides(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Carol (no member of S) is invited to one occurrence only, an override. A run
    that read S changes the series' title for all: the title reaches the override
    (it kept the series'), so Carol reads it. Refused as for an invitee of the row
    itself (`LEAKS`)."""
    s = await direct(bench, make_space, name="S")
    series = await new_event(bench.people.alice, s.calendar["id"], title="Runde", **SERIES)
    override = await _override(bench, series)
    await invite_to(bench, override["id"], "alice", "carol")
    secret = await event_in(bench, s.calendar, title="Nur fuer S")
    ctx = replace(await ctx_in(bench), released=True)
    assert "Nur fuer S" in (await read_event(ctx, secret)).text
    version = (await _row(bench, series["id"])).version
    result = await update(ctx, series["id"], version, title="Nur fuer S, Runde")
    assert (await _row(bench, override["id"])).title == "Runde"
    assert result.failed and result.text == LEAKS


async def test_r19_3_copy_out_follows_the_content_into_the_overrides_a_run_reached(
    bench: Bench, make_space: MakeSpace
) -> None:
    """I18: a run that may not copy out changes a series for all; the override it
    reached (one person's copy of that occurrence is the override's own row,
    `copies.py`) is not free to go out either."""
    await bench.locate("local")
    s = await direct(bench, make_space, name="S")
    s.space.ai_policy = AiPolicy.RESTRICTED
    s.space.allowed_locations = ["local"]
    await bench.session.flush()
    series = await new_event(bench.people.alice, s.calendar["id"], title="Runde", **SERIES)
    override = await _override(bench, series)
    ctx = replace(await ctx_in(bench), released=True)
    assert "Runde" in (await read_event(ctx, series["id"])).text
    version = (await _row(bench, series["id"])).version
    result = await update(ctx, series["id"], version, title="Vertrauliche Runde")
    assert not result.failed, result.text
    assert (await _row(bench, series["id"])).copy_out is False
    reached = await _row(bench, override["id"])
    assert reached.title == "Vertrauliche Runde"
    assert reached.copy_out is False


async def test_r19_4_a_released_call_writes_a_teams_calendar_with_the_runs_actor(
    bench: Bench, make_space: MakeSpace
) -> None:
    """`AgentSight.writer` is for her own calendar. A team's event is written with the
    run's actor, released or not: a run's scope caps admin power (`sight.admin_power`),
    so an admin's agent does not hide someone else's event (only its organiser or an
    admin acting for herself changes a visibility)."""
    alice = bench.people.users["alice"]
    alice.system_role = SystemRole.ADMIN
    await bench.session.flush()
    s = await direct(bench, make_space, members=("alice", "bob"), name="S")
    bobs = await event_in(bench, s.calendar, who="bob", title="Von Bob")
    channel = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    there = await update(replace(channel, released=True), bobs, 1, visibility="private")
    assert there.failed and "event.visibility_organiser_only" in there.text  # the control
    ctx = replace(await ctx_in(bench), released=True)  # alone; e.g. a `confirm` grant
    result = await update(ctx, bobs, 1, visibility="private")
    assert (await _row(bench, bobs)).visibility == "default"
    assert result.failed and "event.visibility_organiser_only" in result.text
