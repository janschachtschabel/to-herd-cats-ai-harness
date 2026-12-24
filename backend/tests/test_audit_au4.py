"""Audit 4: proofs that fail until the finding is fixed.

- AU4-1: a run cancelled while its model call is under way books that call's usage: it
  is paid for (`docs/AI-AGENTS.md`) and every model call is a `usage_record`
  (`docs/AI.md`), so a budget cannot be passed by cancelling.
- AU4-2: one release runs one call, also when a provider gives two calls of one answer
  the same id.
- AU4-3: a release whose external call is refused before the gate is settled."""

import asyncio
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.agents.approvals.models import Approval
from app.modules.agents.executor_repository import claim
from app.modules.agents.run_models import StopReason
from app.modules.ai.models import UsageRecord
from app.modules.tickets.models import WorkItem
from app.runtime import loop
from tests.factories_agents import LEASE, Bench
from tests.factories_external import Ext
from tests.factories_tools import call
from tests.factories_writing import Work, events
from tests.support import openai_stub
from tests.test_approvals import confirm, decide
from tests.test_run_external_writes import asked
from tests.test_run_external_writes import decide as decide_external


async def test_a_call_under_way_at_a_cancel_is_booked(bench: Bench) -> None:
    bench.stub.state.replies.append({"content": "Zu spät.", "delay": 1.0})
    run_id = (await bench.say("Hi"))["agent_run"]["id"]
    async with bench.unit()() as session:
        claimed = await claim(session, LEASE)
    assert claimed is not None
    running = asyncio.create_task(bench.executor().execute(claimed))
    while not bench.stub.state.log:  # the call is at the provider  # noqa: ASYNC110
        await asyncio.sleep(0.01)
    r = await bench.people.alice.post(f"/api/runs/{run_id}/cancel")
    assert r.status_code == 200, r.text
    assert await running == StopReason.CANCELLED
    assert len(bench.stub.state.log) == 1  # answered, with its tokens
    booked = await bench.session.scalar(select(func.count()).select_from(UsageRecord))
    assert booked == 1


@pytest.fixture
def same_call_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    """A provider that gives every call of an answer the same id."""
    chat = openai_stub._chat

    def same_ids(reply: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
        answer = chat(reply, body)
        for made in answer["choices"][0]["message"].get("tool_calls", []):
            made["id"] = "call_x"
        return answer

    monkeypatch.setattr(openai_stub, "_chat", same_ids)


async def _twice_on_one_release(work: Work) -> int:
    """The tickets made once the first of two identical calls was released."""
    await confirm(work, "create_ticket")
    args = {"space_id": str(work.space.id), "title": "Einmal", "description_md": "x"}
    twice = call("create_ticket", **args)["tool_calls"] * 2
    work.bench.stub.state.replies.extend([{"tool_calls": twice}, {"content": "Erledigt."}])
    await work.bench.say("Bitte ein Ticket")
    assert await work.bench.run_next() is None  # waits
    items = (await work.bench.people.alice.get("/api/approvals")).json()["items"]
    (approval,) = items
    assert (await decide(work, approval, "approve")).status_code == 200
    await work.bench.run_next()
    made = await work.bench.session.scalar(
        select(func.count()).select_from(WorkItem).where(WorkItem.title == "Einmal")
    )
    return made or 0


@pytest.mark.usefixtures("same_call_ids")
async def test_one_release_runs_one_call(work: Work) -> None:
    assert await _twice_on_one_release(work) == 1
    rows = (await work.bench.session.scalars(select(Approval).order_by(Approval.id))).all()
    assert [(a.state, a.outcome) for a in rows] == [("approved", "ran"), ("pending", None)]


@pytest.mark.usefixtures("same_call_ids")
async def test_a_used_release_runs_nothing_more(
    work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The gate holds by itself: a call that finds its release used up does not run."""
    monkeypatch.setattr(loop, "distinct", lambda message: message)
    assert await _twice_on_one_release(work) == 1
    assert "approval_used" in work.bench.stub.state.texts()


async def test_a_release_whose_call_is_refused_is_settled(ext: Ext) -> None:
    """AU4-3: the server is switched off after the release: nothing is sent, the run
    ends, and the card must not go on saying the agent carries it out shortly."""
    approval = await asked(ext, title="Login kaputt")
    r = await decide_external(ext, approval, "approve")
    assert r.status_code == 200, r.text
    await ext.patch_server(enabled=False)
    assert await ext.bench.run_next() == StopReason.COMPLETED
    assert ext.stub.state.calls == []
    shown = (await ext.bench.people.alice.get(f"/api/approvals/{approval['id']}")).json()
    assert shown["outcome"] == "stale"


async def test_a_run_ended_before_it_came_back_settles_its_release(ext: Ext) -> None:
    approval = await asked(ext, title="Login kaputt")
    assert (await decide_external(ext, approval, "approve")).status_code == 200
    r = await ext.bench.people.alice.post(f"/api/runs/{approval['run_id']}/cancel")
    assert r.status_code == 200, r.text
    assert ext.stub.state.calls == []
    shown = (await ext.bench.people.alice.get(f"/api/approvals/{approval['id']}")).json()
    assert (shown["state"], shown["outcome"]) == ("approved", "stale")
    (settled,) = await events(ext.bench.session, "approval.settled")
    assert settled.payload["approval_id"] == approval["id"]
