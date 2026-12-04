"""Plan M10 review focus 2 and 5, task 18: the private event on the agents' calendar
tools. For a reader of its calendar it is times and "busy" on every tool, alone with
the agent or in the space; for its organiser it is hers, so in full only alone with
the agent (marking the run) and busy in the space; for an outsider it is not there;
`find_free_time` gives its times and never a word of it."""

from typing import Any

from app.modules.agents.toolbox.base import NOT_FOUND, ToolContext
from app.runtime.loop import ToolResult
from tests.factories_agent_calendar import (
    ctx_in,
    find_free_time,
    list_calendars,
    list_events,
    read_event,
)
from tests.factories_agents import Bench, open_agent_dm
from tests.factories_calendar import (
    SECRET,
    PrivateEvent,
    private_event,  # noqa: F401
)
from tests.test_run_scope_places import channel_in


async def _paths(ctx: ToolContext, private: PrivateEvent) -> list[ToolResult]:
    window = (private.start, private.end)
    return [
        await list_events(ctx, *window),
        await read_event(ctx, private.event["id"]),
        await list_calendars(ctx),
        await find_free_time(
            ctx, private.organiser.id, start="2026-11-23T00:00:00Z", end="2026-11-24T00:00:00Z"
        ),
    ]


def _said(results: list[ToolResult]) -> str:
    return "\n".join(f"{r.text} {r.attrs}" for r in results)


async def _places(bench: Bench, private: PrivateEvent, who: Any) -> list[ToolContext]:
    """`who`'s DM alone with the agent and a channel of the event's space."""
    client = {private.reader: private.reader_client, private.organiser: private.organiser_client}
    dm = await open_agent_dm(client.get(who, private.outsider_client), bench.agent)
    channel = await channel_in(bench, private.space) if who is private.reader else None
    places = [await ctx_in(bench, dm["id"], user=who)]
    if channel is not None:
        places.append(await ctx_in(bench, channel.id, user=who))
    return places


async def test_a_reader_gets_only_busy_times_on_every_tool(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await bench.join(private_event.space)
    for ctx in await _places(bench, private_event, private_event.reader):
        results = await _paths(ctx, private_event)
        said = _said(results)
        assert SECRET not in said
        assert "busy 2026-11-23 09:00–10:00" in results[0].text
        assert results[1].text.startswith("busy 2026-11-23 10:00–11:00")
        assert "busy 2026-11-23 10:00–11:00" in results[3].text
        assert ctx.reads.personal is False


async def test_its_organiser_reads_it_alone_with_the_agent_and_busy_in_the_space(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await bench.join(private_event.space)
    (alone,) = await _places(bench, private_event, private_event.organiser)
    assert f"{SECRET}-Text" in (await read_event(alone, private_event.event["id"])).text
    assert alone.reads.personal is True
    channel = await channel_in(bench, private_event.space)
    there = await ctx_in(bench, channel.id, user=private_event.organiser)
    assert SECRET not in _said(await _paths(there, private_event))
    assert there.reads.personal is False


async def test_an_outsider_finds_nothing(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await bench.join(private_event.space)
    (alone,) = await _places(bench, private_event, private_event.outsider)
    results = await _paths(alone, private_event)
    assert SECRET not in _said(results)
    assert results[1].text == NOT_FOUND and "event id" not in results[0].text
    assert alone.reads.spaces == set()
