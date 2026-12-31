"""An AI member that works on its own acts on what it is asked without a card: the AI chat
therefore asks the person before it asks such an agent, and the card says so (joint review
since 1.4.0, B2)."""

from typing import Any

import pytest
from sqlalchemy import func, select, update

from app.modules.agents.approvals.models import Approval, ApprovalOutcome
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.models import AgentTool
from app.modules.agents.run_models import StopReason
from tests.factories_agent_mail_writing import decide, pending
from tests.factories_agents import Bench
from tests.factories_assistant import Chatting, call, chatting
from tests.test_wiki_care import own_space, pages_of
from tests.test_wiki_care import set_up as set_up_care

__all__ = ["chatting"]


async def _asks(bench: Bench) -> int:
    return await bench.session.scalar(select(func.count()).select_from(RunAsk)) or 0


def _ask(agent_id: Any) -> dict[str, Any]:
    return call("ask_agent", {"agent_id": str(agent_id), "question": "Leg die Seite Neu an."})


async def test_an_agent_on_its_own_is_asked_only_after_her_release(chatting: Chatting) -> None:
    bench, alice = chatting.bench, chatting.bench.people.alice
    sid = (await own_space(alice))["id"]
    agent = (await set_up_care(alice, sid))["carer"]["agent_id"]  # it writes pages by itself
    await chatting.ask("Lass Neu anlegen", _ask(agent))
    assert await chatting.run() is None
    assert await _asks(bench) == 0
    [asked] = await pending(alice)
    assert asked["summary"] == f"ask_agent: agent_id={agent}, on_its_own=true"
    await decide(alice, asked, "approve")
    assert await chatting.run() is None  # now the question goes out, and the chat waits
    assert await _asks(bench) == 1
    page = {"space_id": sid, "title": "Neu", "content_md": "x"}
    bench.stub.state.replies.extend([call("create_page", page), {"content": "Angelegt."}])
    assert await chatting.run() == StopReason.COMPLETED
    assert "Neu" in await pages_of(bench, sid)
    assert await chatting.settle() == 1
    bench.stub.state.replies.append({"content": "Erledigt."})
    assert await chatting.run() == StopReason.COMPLETED
    assert "Erledigt." in await chatting.said()


async def test_another_agent_is_asked_at_once(chatting: Chatting) -> None:
    await chatting.ask("Frag Ava", _ask(chatting.bench.agent.id))
    assert await chatting.run() is None
    assert await _asks(chatting.bench) == 1
    assert await pending(chatting.bench.people.alice) == []


@pytest.mark.parametrize("was", [False, True], ids=["switched on since", "still on"])
async def test_the_release_holds_only_for_what_the_card_said(chatting: Chatting, was: bool) -> None:
    """Every question asks here (the tool on `confirm`): one released for an agent that
    asks before it acts does not go to one that no longer does."""
    bench = chatting.bench
    bench.agent.autonomous = was
    await bench.session.execute(
        update(AgentTool).where(AgentTool.tool == "ask_agent").values(policy="confirm")
    )
    await chatting.ask("Frag Ava", _ask(bench.agent.id))
    assert await chatting.run() is None
    [asked] = await pending(bench.people.alice)
    assert ("on_its_own" in asked["summary"]) is was
    bench.agent.autonomous = True
    await bench.session.flush()
    await decide(bench.people.alice, asked, "approve")
    bench.stub.state.replies.append({"content": "Dann nicht."})
    await chatting.run()
    outcome = await bench.session.scalar(select(Approval.outcome))
    assert outcome == (ApprovalOutcome.RAN if was else ApprovalOutcome.STALE)
    assert await _asks(bench) == int(was)
