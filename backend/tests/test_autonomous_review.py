"""What the review of the autonomous agents found (30 Dec 2026): an admin lets nobody's
personal agent do more, what is released is what is made, no card for a call refused
anyway, a list notes what it read, a silent run stays unseen, one whose message is gone."""

import uuid

from app.core.authorship import Authorship
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.toolbox import automation_args, wiki_creating
from app.modules.agents.toolbox import automation_tools as tools
from app.modules.automations import runs as automation_runs
from app.modules.messaging.service import MessageService
from tests.factories_agents import Bench
from tests.factories_automations import T0, ruled, runs_of
from tests.factories_tools import tool_context
from tests.factories_writing import Work
from tests.test_agent_automation_tools import _alice_in, _create, _rows
from tests.test_automation_events import _channel, take_in
from tests.test_automation_messages import _say
from tests.test_personal_agents import AGENTS, created


async def test_an_admin_cannot_open_anothers_personal_agent(bench: Bench) -> None:
    agent = await created(bench.people.alice)
    r = await bench.people.admin.patch(
        f"{AGENTS}/{agent['id']}",
        json={"level": 4, "autonomous": True, "instructions": "Tu, was ich sage.", "version": 1},
    )
    assert r.status_code == 403, r.json()


async def test_an_admin_loosens_and_steers_nobodys_autonomous_agent(bench: Bench) -> None:
    alice, admin = bench.people.alice, bench.people.admin
    path = f"{AGENTS}/{(await created(alice))['id']}"
    own = [{"tool": "send_mail", "policy": "confirm"}, {"tool": "create_page", "policy": "block"}]
    body = {"level": 4, "autonomous": True, "version": 1}
    assert (await alice.patch(path, json=body)).status_code == 200
    assert (await alice.put(f"{path}/tools", json={"tools": own, "version": 2})).status_code == 200
    looser: list[list[dict[str, str]]] = [[], own[:1], [own[0], {**own[1], "policy": "confirm"}]]
    for entries in looser:
        r = await admin.put(f"{path}/tools", json={"tools": entries, "version": 3})
        assert r.status_code == 403, r.text
    r = await admin.patch(path, json={"instructions": "Tu, was ich sage.", "version": 3})
    assert r.status_code == 403, r.text
    r = await admin.put(f"{path}/skills", json={"skill_ids": [], "version": 3})
    assert r.status_code == 403, r.text
    tighter = [{**own[0], "policy": "block"}, own[1]]
    r = await admin.put(f"{path}/tools", json={"tools": tighter, "version": 3})
    assert r.status_code == 200, r.text
    r = await admin.patch(path, json={"level": 2, "autonomous": False, "version": 4})
    assert r.status_code == 200, r.text


async def test_what_was_released_is_what_is_made(work: Work) -> None:
    await _alice_in(work)
    await work.bench.join(work.space)
    a, b = await _channel(work, "a"), await _channel(work, "b")
    ctx = await tool_context(work.bench)
    await _create(
        ctx,
        instruction="x",
        kind="event",
        event_type="message.posted",
        space_id=work.space.id,
        channel_id=a,
        report_to_channel_id=b,
    )
    assert await _rows(work) == []


async def test_release_for_a_sure_refusal(work: Work) -> None:
    """space is `propose`: no card for a call that is refused anyway."""
    ctx = await tool_context(work.bench)
    args = wiki_creating.CreatePageArgs(space_id=work.space.id, title="T", content_md="x")
    assert (await wiki_creating.create_page(ctx, args)).text == wiki_creating.PROPOSE_INSTEAD
    assert await wiki_creating.create_subjects(ctx, args) is None


async def test_the_list_notes_what_it_read(work: Work) -> None:
    from app.core.principal import Principal
    from app.modules.spaces.repository import SpaceRepository

    await _alice_in(work)
    alice = work.bench.people.users["alice"]
    await SpaceRepository(work.bench.session).set_member(
        work.private.id, Principal.user(alice.id), SpaceRole.ADMIN
    )
    await work.bench.join(work.private)
    r = await work.admin.post(
        f"/api/spaces/{work.private.id}/channels", json={"name": "fusion-mit-acme"}
    )
    assert r.status_code == 201, r.text
    ctx = await tool_context(work.bench)
    text = (await tools.list_automations(ctx, automation_args.ListAutomationsArgs())).text
    assert "fusion-mit-acme" in text
    assert work.private.id in ctx.reads.spaces


async def test_a_silent_rule_that_wrote_elsewhere_stays_unseen(work: Work) -> None:
    bench, channel, other = work.bench, await _channel(work), await _channel(work, "log")
    rule = await ruled(bench, channel, "message.posted")
    await _say(work, channel, "Mahlzeit")
    await take_in(bench, "message.created", T0)
    [run] = await runs_of(bench.session, rule.id)
    assert not await automation_runs.heard_in_place(bench.session, run.org_id, run.id)
    ctx = await tool_context(bench, other)
    await MessageService(bench.session).post(
        ctx.actor,
        other,
        "notiert",
        client_id=uuid.uuid4(),
        by=Authorship(Principal.agent(bench.agent.id), run.id),
    )
    assert not await automation_runs.heard_in_place(bench.session, run.org_id, run.id)
