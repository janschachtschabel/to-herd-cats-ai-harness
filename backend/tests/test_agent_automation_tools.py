"""Automatic tasks in words (design 2026-12-30, S7): alone with the person the agent
lists her automatic tasks and sets up new ones, each only after her release, with her
rights and by every rule of the API; never anywhere else, never from an automation's own
run, never for the AI chat."""

import uuid
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import automation_args
from app.modules.agents.toolbox import automation_tools as tools
from app.modules.agents.toolbox.base import Grant, ToolContext
from app.modules.agents.toolbox.catalog import CATALOG, offered
from app.modules.agents.toolbox.policy import effective, watched
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.ai.models import AiPolicy
from app.modules.automations.models import Automation
from app.modules.spaces.repository import SpaceRepository
from tests.factories_agent_mail_writing import decide, pending
from tests.factories_tools import call, tool_context
from tests.factories_writing import Work
from tests.test_automation_events import _channel
from tests.test_run_scope_places import channel_in

WEEKLY = {"instruction": "Schreib den Wochenbericht.", "kind": "recurring", "cron": "0 8 * * 1"}
RULE = {"instruction": "Ordne ein.", "kind": "event", "event_type": "ticket.created"}


async def _alice_in(work: Work, role: SpaceRole = SpaceRole.ADMIN) -> None:
    alice = work.bench.people.users["alice"]
    alice.time_zone = "Europe/Berlin"
    await SpaceRepository(work.bench.session).set_member(
        work.space.id, Principal.user(alice.id), role
    )


async def _create(ctx: ToolContext, **fields: Any) -> str:
    args = automation_args.CreateAutomationArgs.model_validate(fields)
    return (await tools.create_automation(replace(ctx, released=True), args)).text


async def _rows(work: Work) -> list[Automation]:
    return list(await work.bench.session.scalars(select(Automation).order_by(Automation.id)))


async def test_a_run_sets_one_up_only_after_her_release(work: Work) -> None:
    bench, alice = work.bench, work.bench.people.alice
    await _alice_in(work)
    bench.agent.level = 2
    bench.agent.autonomous = True  # working on its own changes nothing here
    await bench.session.flush()
    await bench.say("Mach mir jeden Montag um 8 einen Wochenbericht.")
    bench.stub.state.replies.append(call("create_automation", **WEEKLY))
    assert await bench.run_next() is None  # it waits
    assert await _rows(work) == []
    [asked] = await pending(alice)
    assert asked["tool"] == "create_automation"
    await decide(alice, asked, "approve")
    bench.stub.state.replies.append({"content": "Eingerichtet."})
    assert await bench.run_next() == StopReason.COMPLETED
    [made] = await _rows(work)
    assert (made.owner_user_id, made.agent_id) == (bench.people.users["alice"].id, bench.agent.id)
    assert (made.cron, made.time_zone) == ("0 8 * * 1", "Europe/Berlin")
    assert str(made.conversation_id) == bench.dm_id


@pytest.mark.parametrize(
    ("profile", "named", "applies"),
    [
        ("Europe/Berlin", None, "Europe/Berlin"),
        (None, None, "UTC"),
        (None, "Asia/Tokyo", "Asia/Tokyo"),
    ],
)
async def test_the_card_names_the_zone_that_will_apply(
    work: Work, profile: str | None, named: str | None, applies: str
) -> None:
    await _alice_in(work)
    work.bench.people.users["alice"].time_zone = profile
    await work.bench.session.flush()
    await work.bench.say("Mach mir jeden Montag um 8 einen Wochenbericht.")
    zone = {"time_zone": named} if named else {}
    work.bench.stub.state.replies.append(call("create_automation", **WEEKLY, **zone))
    assert await work.bench.run_next() is None
    [asked] = await pending(work.bench.people.alice)
    assert asked["summary"] == f"create_automation: time_zone={applies}"


async def test_another_zone_since_the_card_makes_the_release_stale(work: Work) -> None:
    bench, alice = work.bench, work.bench.people.alice
    await _alice_in(work)
    await bench.session.flush()
    await bench.say("Mach mir jeden Montag um 8 einen Wochenbericht.")
    bench.stub.state.replies.append(call("create_automation", **WEEKLY))
    assert await bench.run_next() is None
    [asked] = await pending(alice)
    bench.people.users["alice"].time_zone = "Asia/Tokyo"
    await bench.session.flush()
    await decide(alice, asked, "approve")
    bench.stub.state.replies.append({"content": "Nicht eingerichtet."})
    assert await bench.run_next() == StopReason.COMPLETED
    assert await _rows(work) == []


async def test_a_refused_one_asks_for_no_release(work: Work) -> None:
    await _alice_in(work, SpaceRole.VIEWER)
    ctx = await tool_context(work.bench)
    channel = await _channel(work)
    for fields, code in (
        ({**WEEKLY, "cron": "* * * * *"}, "automation.too_frequent"),
        ({**RULE, "report_to_channel_id": channel}, "automation.not_allowed"),
        ({**WEEKLY, "report_to_channel_id": uuid.uuid4()}, "conversation.not_found"),
    ):
        args = automation_args.CreateAutomationArgs.model_validate(fields)
        assert await tools.automation_subjects(ctx, args) is None
        assert (await tools.create_automation(ctx, args)).text == f"Refused ({code})."
    unreleased = automation_args.CreateAutomationArgs.model_validate(WEEKLY)
    assert (await tools.create_automation(ctx, unreleased)).text == tools.UNRELEASED
    assert await _rows(work) == []


async def test_only_alone_with_her_and_never_from_an_automations_run(work: Work) -> None:
    await _alice_in(work)
    alone = await tool_context(work.bench)
    channel = await channel_in(work.bench, work.space)
    elsewhere = await tool_context(work.bench, channel.id)
    own = replace(alone, run=replace(alone.run, own_automation=True))
    rule = replace(alone, run=replace(alone.run, event_rule=True))
    for ctx in (elsewhere, own, rule):
        assert await _create(ctx, **WEEKLY) == tools.ONLY_ALONE
        listed = await tools.list_automations(ctx, automation_args.ListAutomationsArgs())
        assert listed.text == tools.ONLY_ALONE
    assert await _rows(work) == []


async def test_the_list_names_what_a_new_one_needs(work: Work) -> None:
    await _alice_in(work)
    await work.bench.join(work.space)
    channel = await _channel(work, "fragen")
    ctx = await tool_context(work.bench)
    made = await _create(
        ctx,
        instruction="Beantworte Fragen.",
        kind="event",
        event_type="message.posted",
        space_id=work.space.id,
        channel_id=channel,
    )
    assert made.startswith("Automatic task id=")
    text = (await tools.list_automations(ctx, automation_args.ListAutomationsArgs())).text
    assert "Europe/Berlin" in text and f"space id={work.space.id}" in text
    assert f"channel id={channel} 'fragen'" in text
    assert "event=message.posted" in text and "'Beantworte Fragen.'" in text
    assert str(work.private.id) not in text  # she is no member there
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    closed = (await tools.list_automations(ctx, automation_args.ListAutomationsArgs())).text
    assert f"channel id={channel} " not in closed


async def test_into_a_channel_the_audience_rule_holds(work: Work) -> None:
    await _alice_in(work)
    await work.bench.join(work.space)
    channel = await _channel(work)
    ctx = await tool_context(work.bench)
    ctx.reads.spaces.add(work.private.id)
    assert await _create(ctx, **WEEKLY, report_to_channel_id=channel) == LEAKS
    clean = await tool_context(work.bench)
    made = await _create(clean, **RULE, report_to_channel_id=channel)
    assert made.startswith("Automatic task id=")
    [row] = await _rows(work)
    assert (row.conversation_id, row.watch_space_id) == (channel, None)


async def test_heartbeats_take_the_whole_day_unless_told(work: Work) -> None:
    await _alice_in(work)
    ctx = await tool_context(work.bench)
    await _create(ctx, instruction="Sieh ins Postfach.", kind="heartbeat", interval_minutes=60)
    [row] = await _rows(work)
    assert row.active_days == [1, 2, 3, 4, 5, 6, 7] and row.active_from == row.active_until


@pytest.mark.parametrize(
    "fields",
    [
        {"instruction": "x", "kind": "once"},
        {"instruction": "x", "kind": "event", "event_type": "page.changed"},
        {"instruction": " ", "kind": "recurring", "cron": "0 8 * * 1"},
    ],
)
def test_incomplete_arguments_are_a_bad_call(fields: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        automation_args.CreateAutomationArgs.model_validate(fields)


def test_its_release_is_never_lifted_and_the_chat_has_neither_tool() -> None:
    spec = CATALOG["create_automation"]
    assert effective(4, spec, Grant.ALLOW) == Grant.CONFIRM
    assert watched(Grant.CONFIRM, spec, event_rule=False, autonomous=True) == Grant.CONFIRM
    both = {"list_automations", "create_automation"}
    assert not both & {s.name for s in offered(assistant=True)}
    assert both <= {s.name for s in offered(assistant=False)}
