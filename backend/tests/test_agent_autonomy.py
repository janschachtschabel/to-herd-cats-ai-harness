"""Agents that work on their own (Jan, 30 Dec 2026; design
`2026-12-30-agenten-selbststaendig-design.md`, S1 and S2): with `autonomous` on, a run an
event woke or that read an e-mail writes inside the app without a release; what leaves
the app, and every entry `confirm`, still asks. A personal agent's owner sets it, and the
level up to 3."""

import pytest

from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox.base import Grant, ToolSpec
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import effective, watched
from tests.factories_agents import Bench
from tests.factories_automations import T0, ruled, runs_of
from tests.factories_outside import outside_ticket
from tests.factories_personal import pending
from tests.factories_tickets import new_ticket
from tests.factories_writing import Work, set_level
from tests.test_automation_events import _channel, take_in
from tests.test_outside_mark_runs import _external, _posted, _then_post
from tests.test_personal_agents import AGENTS, create, created
from tests.test_run_policy import call

ASKS_ALWAYS = ("send_mail", "invite_external")


def _watched(spec: ToolSpec, grant: Grant = Grant.ALLOW, **where: bool) -> Grant:
    return watched(grant, spec, **{"event_rule": False, **where}, autonomous=True)


def test_only_what_leaves_the_app_still_asks() -> None:
    for spec in CATALOG.values():
        for where in ({"event_rule": True}, {"outside": True}):
            assert _watched(spec, **where) == Grant.ALLOW, spec.name
            assert _watched(spec, Grant.CONFIRM, **where) == Grant.CONFIRM
            assert _watched(spec, Grant.BLOCK, **where) == Grant.BLOCK
    for name in ASKS_ALWAYS:  # their floor, whatever the switch says
        assert effective(4, CATALOG[name], None) == Grant.CONFIRM
    external = _external(CATALOG["search"])
    assert _watched(external, event_rule=True) == Grant.CONFIRM
    assert _watched(external, outside=True) == Grant.CONFIRM


async def set_autonomous(bench: Bench, on: bool = True) -> None:
    path = f"{AGENTS}/{bench.agent.id}"
    now = (await bench.people.admin.get(path)).json()
    r = await bench.people.admin.patch(path, json={"version": now["version"], "autonomous": on})
    assert r.status_code == 200, r.text
    assert r.json()["autonomous"] is on


async def test_the_switch_is_off_unless_said_and_is_audited(bench: Bench) -> None:
    admin = bench.people.admin
    shown = (await admin.get(f"{AGENTS}/{bench.agent.id}")).json()
    assert shown["autonomous"] is False
    await set_autonomous(bench)
    entries = (await admin.get("/api/admin/audit", params={"action": "agent.updated"})).json()[
        "items"
    ]
    assert entries[0]["details"]["changes"]["autonomous"] == {"from": False, "to": True}


@pytest.mark.parametrize("on", [False, True])
async def test_a_rules_run_writes_without_a_release_only_with_the_switch(
    work: Work, on: bool
) -> None:
    bench = work.bench
    await set_level(bench, 3)
    await set_autonomous(bench, on)
    rule = await ruled(bench, await _channel(work))
    await new_ticket(bench.people.alice, work.space.id, "Neu")
    await take_in(bench, "ticket.created", T0)
    assert len(await runs_of(bench.session, rule.id)) == 1
    bench.stub.state.replies.extend([await _then_post(work), {"content": "fertig"}])
    ended = await bench.run_next()
    assert ended == (StopReason.COMPLETED if on else None)
    assert len(await _posted(work)) == (1 if on else 0)


@pytest.mark.parametrize("on", [False, True])
async def test_after_an_email_it_writes_without_a_release_only_with_the_switch(
    work: Work, on: bool
) -> None:
    bench = work.bench
    ticket = await outside_ticket(work)
    await set_level(bench, 3)
    await set_autonomous(bench, on)
    bench.stub.state.replies.extend(
        [call("read_ticket", key=ticket["key"]), await _then_post(work), {"content": "fertig"}]
    )
    await bench.say("Mach das")
    ended = await bench.run_next()
    assert ended == (StopReason.COMPLETED if on else None)
    assert len(await _posted(work)) == (1 if on else 0)
    assert len(await pending(bench.people.alice)) == (0 if on else 1)


async def test_an_external_agent_never_works_on_its_own(bench: Bench) -> None:
    admin = bench.people.admin
    body = {
        "name": "Outside",
        "kind": "external",
        "responsible_user_id": bench.people.id("admin"),
    }
    refused = await admin.post(AGENTS, json={**body, "autonomous": True})
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "agent.external_invalid"
    made = (await admin.post(AGENTS, json=body)).json()
    path = f"{AGENTS}/{made['id']}"
    r = await admin.patch(path, json={"version": made["version"], "autonomous": True})
    assert r.status_code == 422 and r.json()["error"]["code"] == "agent.external_invalid"


async def test_an_owner_lets_her_personal_agent_write_on_its_own(bench: Bench) -> None:
    alice = bench.people.alice
    agent = await created(alice)
    path = f"{AGENTS}/{agent['id']}"
    tools = (await alice.get(f"{path}/tools")).json()
    assert tools["max_level"] == 3
    r = await alice.patch(path, json={"level": 3, "autonomous": True, "version": 1})
    assert r.status_code == 200, r.text
    assert (r.json()["level"], r.json()["autonomous"]) == (3, True)
    assert (await create(alice, name="Zweiter", level=3, autonomous=True)).status_code == 201
    out = await alice.patch(path, json={"level": 4, "version": 2})
    assert out.status_code == 403 and out.json()["error"]["code"] == "agent.level_denied"
