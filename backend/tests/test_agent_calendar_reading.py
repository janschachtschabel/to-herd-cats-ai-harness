"""Plan M10 task 18 (decision 20, reading part): an agent's calendar tools read the
calendars of spaces as any of its tools reads (the run's read scope, the AI policy),
others' private events busy only; the asking person's own events in full only where
she is alone with the agent (marking the run), busy times anywhere else, for her
personal agent too."""

from app.core.permissions import SpaceRole
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import SpaceKind
from tests.factories_agent_calendar import (
    ctx_in,
    event_in,
    invite_to,
    list_calendars,
    list_events,
    own_event,
    personal_channel,
    read_event,
    team,
)
from tests.factories_agents import Bench, open_agent_dm
from tests.factories_spaces import MakeSpace
from tests.test_personal_agent_reach import pia
from tests.test_run_scope_places import channel_in


async def test_space_calendars_follow_the_runs_read_scope_and_policy(
    bench: Bench, make_space: MakeSpace
) -> None:
    """In a channel of S: S and the open spaces, not another team the agent reads;
    a space with policy `none` gives nothing, not even a calendar."""
    s = await team(bench, make_space, name="S")
    other = await team(bench, make_space, name="Other")
    opened = await team(bench, make_space, kind=SpaceKind.OPEN, name="Open")
    await event_in(bench, s.calendar, title="S-Termin")
    await event_in(bench, other.calendar, title="Other-Termin")
    await event_in(bench, opened.calendar, title="Open-Termin")
    channel = (await channel_in(bench, s.space)).id
    ctx = await ctx_in(bench, channel)
    listed = (await list_events(ctx)).text
    assert "S-Termin" in listed and "Open-Termin" in listed and "Other-Termin" not in listed
    assert ctx.reads.spaces == {s.space.id, opened.space.id}
    assert ctx.reads.personal is False
    calendars = (await list_calendars(ctx)).text
    assert "S cal" in calendars and "Other cal" not in calendars
    s.space.ai_policy = AiPolicy.NONE
    await bench.session.flush()
    hidden = await ctx_in(bench, channel)
    assert "S-Termin" not in (await list_events(hidden)).text
    assert "S cal" not in (await list_calendars(hidden)).text
    s_event = await event_in(bench, s.calendar, title="Noch einer")
    assert (await read_event(hidden, s_event)).text == NOT_FOUND
    assert s.space.id not in hidden.reads.spaces


async def test_private_events_are_only_busy_in_a_space_place(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Bob's private event in S: busy for a run Alice asks in S's channel and in her
    DM; Alice's own private event in S: busy in the channel (it is hers)."""
    s = await team(bench, make_space, members=("alice", "bob"), name="S")
    bobs = await event_in(bench, s.calendar, "bob", title="Bobs Geheimnis", visibility="private")
    hers = await event_in(bench, s.calendar, title="Alices Geheimnis", visibility="private")
    channel = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    for ctx in (channel, await ctx_in(bench)):
        text = (await list_events(ctx)).text
        assert (
            "Bobs Geheimnis" not in text and f"busy 2026-11-23 09:00–10:00 event id={bobs}" in text
        )
        assert "Bobs Geheimnis" not in (await read_event(ctx, bobs)).text
    text = (await list_events(channel)).text + (await read_event(channel, hers)).text
    assert "Alices Geheimnis" not in text and channel.reads.personal is False
    assert channel.reads.spaces == {s.space.id}


async def test_own_events_are_readable_only_alone_and_mark_the_run(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Her personal calendar and an event of a team she only attends: in full alone
    with the agent (not a member of either), and the result marks the run."""
    mine = await own_event(bench, title="Zahnarzt", location="Praxis")
    other = await team(bench, make_space, members=("bob",), agent_joins=False, name="Fremd")
    invited = await event_in(bench, other.calendar, "bob", title="Fremdes Treffen")
    await invite_to(bench, invited, "bob", "alice")
    ctx = await ctx_in(bench)
    listed = await list_events(ctx)
    assert "Zahnarzt" in listed.text and "Fremdes Treffen" in listed.text
    assert "(yours)" in listed.text and ctx.reads.personal is True
    assert ctx.reads.spaces == set()  # hers, carried by the mark (outside the run's scope)
    assert "Praxis" in (await read_event(ctx, mine)).text
    calendars = await ctx_in(bench)
    assert "(yours)" in (await list_calendars(calendars)).text and calendars.reads.personal


async def test_own_events_are_only_busy_anywhere_else(bench: Bench, make_space: MakeSpace) -> None:
    """In a channel of S, where Alice is invited to an event of S she does not read
    (she is no member) and has an event she organises in her personal calendar: the
    first busy only, the second not there at all (outside the run's scope)."""
    s = await team(bench, make_space, members=("bob",), name="S")
    invited = await event_in(bench, s.calendar, "bob", title="Nur für Eingeladene")
    await invite_to(bench, invited, "bob", "alice")
    await own_event(bench, title="Zahnarzt")
    await bench.session.flush()
    alices = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    text = (await list_events(alices)).text
    assert "Nur für Eingeladene" not in text and f"event id={invited}" in text
    assert "Zahnarzt" not in text and "busy" in text
    assert "Nur für Eingeladene" not in (await read_event(alices, invited)).text
    assert alices.reads.personal is False


async def test_a_personal_agent_outside_the_dm_alone_gets_only_busy_times_of_the_owners_calendar(
    bench: Bench,
) -> None:
    agent = await pia(bench)
    mine = await own_event(bench, title="Zahnarzt")
    ctx = await ctx_in(bench, await personal_channel(bench), agent=agent)
    text = (await list_events(ctx)).text + (await read_event(ctx, mine)).text
    assert "Zahnarzt" not in text and f"event id={mine}" in text
    calendars = (await list_calendars(ctx)).text
    assert "busy times only here" in calendars
    assert ctx.reads.personal is False


async def test_a_personal_agent_reading_the_owners_calendar_marks_the_run(bench: Bench) -> None:
    """Though it is a member of her personal space (the space's rule would show it)."""
    agent = await pia(bench)
    mine = await own_event(bench, title="Zahnarzt")
    dm = await open_agent_dm(bench.people.alice, agent)
    ctx = await ctx_in(bench, dm["id"], agent=agent)
    assert "Zahnarzt" in (await read_event(ctx, mine)).text
    assert ctx.reads.personal is True


async def test_an_event_the_run_may_not_see_answers_like_an_unknown_id(
    bench: Bench, make_space: MakeSpace
) -> None:
    hidden = await team(bench, make_space, agent_joins=False, name="Hidden")
    event = await event_in(bench, hidden.calendar, title="Unsichtbar")
    await bench.join(hidden.space, SpaceRole.VIEWER)
    s = await team(bench, make_space, name="S")
    ctx = await ctx_in(bench, (await channel_in(bench, s.space)).id)
    assert (await read_event(ctx, event)).text == NOT_FOUND
    assert ctx.reads.spaces == set()
