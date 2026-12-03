"""Plan M10 review focus 2 and 5, task 19: the private event on the agents' proposing and
writing tools. A reader of its calendar (busy only) can neither change it nor add
addresses (`event.private`), and no release is bound to it; an outsider does not find
it; no tool's answer holds a word of it, and the AI mark of an event a run made private
is shown only to whoever sees it in full."""

from app.core.permissions import SpaceRole
from app.modules.agents.toolbox import calendar_write_args as args
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.calendar_write_checks import PRIVATE
from app.modules.agents.toolbox.calendar_writing import event_subjects
from app.modules.spaces.models import AgentWritePolicy
from tests.factories_agent_calendar import ctx_in
from tests.factories_agents import Bench, open_agent_dm
from tests.factories_calendar import (
    SECRET,
    PrivateEvent,
    private_event,  # noqa: F401
)
from tests.factories_calendar_writing import create, invite_external, made_id, propose, update
from tests.test_run_scope_places import channel_in


async def _writable(bench: Bench, private: PrivateEvent) -> None:
    await bench.join(private.space, SpaceRole.EDITOR)
    private.space.agent_write_policy = AgentWritePolicy.DIRECT
    await bench.session.flush()


async def test_a_reader_can_neither_change_it_nor_bind_a_release_to_it(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await _writable(bench, private_event)
    event = private_event.event
    channel = await channel_in(bench, private_event.space)
    dm = await open_agent_dm(private_event.reader_client, bench.agent)
    for place in (channel.id, dm["id"]):
        ctx = await ctx_in(bench, place, user=private_event.reader)
        said = [
            await update(ctx, event["id"], event["version"], title="Offen"),
            await invite_external(ctx, event["id"], event["version"], "gast@example.org"),
        ]
        assert [r.text for r in said] == [PRIVATE, PRIVATE]
        body = args.UpdateEventArgs.model_validate(
            {"event_id": event["id"], "version": event["version"], "title": "Offen"}
        )
        assert await event_subjects(ctx, body) is None
        made = [
            await create(ctx, private_event.calendar["id"]),
            await propose(ctx, event["calendar_id"]),
        ]
        assert SECRET not in " ".join(f"{r.text} {r.attrs}" for r in said + made)
    shown = await private_event.organiser_client.get(f"/api/events/{event['id']}")
    assert shown.json()["title"] == f"{SECRET}-Titel"


async def test_an_outsider_finds_nothing_to_write(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await _writable(bench, private_event)
    dm = await open_agent_dm(private_event.outsider_client, bench.agent)
    ctx = await ctx_in(bench, dm["id"], user=private_event.outsider)
    event = private_event.event
    assert (await update(ctx, event["id"], event["version"], title="x")).text == NOT_FOUND
    assert (await create(ctx, private_event.calendar["id"])).text == NOT_FOUND
    assert (await propose(ctx, private_event.calendar["id"])).text == NOT_FOUND


async def test_the_ai_mark_of_a_private_event_is_its_full_readers_alone(
    bench: Bench,
    private_event: PrivateEvent,  # noqa: F811
) -> None:
    await _writable(bench, private_event)
    channel = await channel_in(bench, private_event.space)
    ctx = await ctx_in(bench, channel.id, user=private_event.organiser)
    made = made_id(
        await create(ctx, private_event.calendar["id"], title=SECRET, visibility="private")
    )
    mine = (await private_event.organiser_client.get(f"/api/events/{made}")).json()
    assert mine["created_by_run_id"] == str(ctx.run.id)
    theirs = (await private_event.reader_client.get(f"/api/events/{made}")).json()
    assert theirs["redacted"] is True and theirs["created_by_run_id"] is None
    assert SECRET not in str(theirs)
