"""Plan M10 decision 20 after review R18-2: a calendar tool notes a row read by its
space's rule in `Reads.spaces` (the leak rule and `allowed_actor` see it), a row read
as the asking person's own only in `Reads.own_spaces` (the policy sees it; she need
not read that space), so an invitation into a space only the agent reads never ends
her run."""

from tests.factories_agent_calendar import (
    ctx_in,
    event_in,
    invite_to,
    list_events,
    own_event,
    read_event,
    team,
)
from tests.factories_agents import Bench
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.test_run_scope_places import channel_in


async def test_rows_by_the_spaces_rule_and_her_own_are_noted_apart(
    bench: Bench, make_space: MakeSpace
) -> None:
    ours = await team(bench, make_space, name="Unser Team")
    await event_in(bench, ours.calendar, title="Planung")
    theirs = await team(bench, make_space, members=("bob",), name="Bobs Team")
    invited = await event_in(bench, theirs.calendar, "bob", title="Abstimmung")
    await invite_to(bench, invited, "bob", "alice")
    await own_event(bench, title="Zahnarzt")
    hers = await personal_space_of(bench.session, bench.people.users["alice"])
    alone = await ctx_in(bench)
    text = (await list_events(alone)).text
    assert "Planung" in text and "Abstimmung" in text and "Zahnarzt" in text
    assert alone.reads.spaces == {ours.space.id}
    assert alone.reads.own_spaces == {hers.id, theirs.space.id}
    one = await ctx_in(bench)
    assert "Abstimmung" in (await read_event(one, invited)).text
    assert one.reads.spaces == set() and one.reads.own_spaces == {theirs.space.id}


async def test_outside_the_dm_her_busy_rows_are_noted_as_hers(
    bench: Bench, make_space: MakeSpace
) -> None:
    """In a channel of a team she and the agent share, her invitation there shows as
    busy only and counts as hers; the team's own event counts as read."""
    shared = await team(bench, make_space, members=("alice", "bob"), name="Geteilt")
    await event_in(bench, shared.calendar, title="Planung")
    mine = await event_in(bench, shared.calendar, "bob", title="Vier Augen", visibility="private")
    await invite_to(bench, mine, "bob", "alice")
    ctx = await ctx_in(bench, (await channel_in(bench, shared.space)).id)
    text = (await list_events(ctx)).text
    assert "Planung" in text and "Vier Augen" not in text and f"event id={mine}" in text
    assert ctx.reads.spaces == {shared.space.id} and ctx.reads.own_spaces == {shared.space.id}
    assert not ctx.reads.personal


async def test_alone_her_rows_left_out_for_the_scope_are_counted_only(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Review R18-5: she organises two events (one a series) and attends one more in a
    team she reads and the agent does not: alone with the agent, `list_events` says
    three are left out, and nothing of them; elsewhere nothing."""
    hidden = await team(bench, make_space, agent_joins=False, members=("alice", "bob"), name="Q")
    await event_in(bench, hidden.calendar, title="Geheim-Eins")
    await event_in(bench, hidden.calendar, title="Geheim-Serie", rrule="FREQ=DAILY;COUNT=3")
    theirs = await event_in(bench, hidden.calendar, "bob", title="Geheim-Drei")
    await invite_to(bench, theirs, "bob", "alice")
    await event_in(bench, hidden.calendar, "bob", title="Geheim-Fremd")  # not hers
    alone = await list_events(await ctx_in(bench))
    assert "3 more of the person's own events" in alone.text and "Geheim" not in alone.text
    shared = await team(bench, make_space, name="Geteilt")
    there = await list_events(await ctx_in(bench, (await channel_in(bench, shared.space)).id))
    assert "more of the person's own events" not in there.text
