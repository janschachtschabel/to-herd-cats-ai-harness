"""The AI chat while it waits for an agent it asked: many questions overdue, what the run
view says it waits for, long ids and answers; and the agents' own pages for the assistant."""

from dataclasses import replace
from datetime import timedelta

import pytest
from pydantic_ai.messages import ToolCallPart
from sqlalchemy import select, update

from app.core.models_base import utcnow
from app.core.permissions import SpaceRole
from app.modules.agents import asks, control
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.executor_repository import claim
from app.modules.agents.run_models import Run, RunState, StopReason
from app.runtime import call_ids, loop
from tests.factories_agents import LEASE, make_agent, open_agent_dm
from tests.factories_assistant import Chatting, call, chatting, make_connection, open_chat
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting", "make_connection", "open_agent_dm"]


async def test_many_questions_overdue_at_once_all_go_on(
    chatting: Chatting, monkeypatch: pytest.MonkeyPatch
) -> None:
    """More questions due than one batch (here 1 instead of 50), e.g. after an outage."""
    monkeypatch.setattr(asks, "BATCH", 1)
    monkeypatch.setattr(control, "SWEEP_BATCH", 1)
    bench = chatting.bench
    other = await make_agent(bench.session, bench.people, bench.connection.id, name="Ben")
    second = await open_chat(bench)
    ask = {"question": "Wie viele?"}
    await chatting.ask("a", call("ask_agent", {"agent_id": str(bench.agent.id), **ask}))
    assert await chatting.run() is None
    async with bench.unit()() as session:
        assert await claim(session, LEASE) is not None  # Ava is at work
    await chatting.ask("b", call("ask_agent", {"agent_id": str(other.id), **ask}), chat=second)
    assert await chatting.run() is None
    async with bench.unit()() as session:
        assert await claim(session, LEASE) is not None  # so is Ben
    past = utcnow() - timedelta(minutes=1)
    await bench.session.execute(update(RunAsk).values(expires_at=past))
    await bench.session.execute(
        update(Run).where(Run.state == RunState.WAITING).values(wait_until=past)
    )
    async with bench.unit()() as session:  # as `runs.sweep_once`
        now = utcnow()
        await asks.settle_due(session, now)
        await control.sweep_waiting(session, now)
    ended = await bench.session.scalars(select(Run.stop_reason).where(Run.stop_reason.is_not(None)))
    assert StopReason.WAITING_TIMEOUT not in list(ended)


async def test_a_long_call_id_of_the_provider_does_not_end_the_chat(
    chatting: Chatting, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Some OpenAI-compatible servers send ids beyond 200 characters (the stub does not)."""

    def lengthened(message):  # type: ignore[no-untyped-def]
        parts = [
            replace(p, tool_call_id=p.tool_call_id + "x" * 300)
            if isinstance(p, ToolCallPart)
            else p
            for p in message.parts
        ]
        return call_ids.distinct(replace(message, parts=parts))

    monkeypatch.setattr(loop, "distinct", lengthened)
    ask = {"agent_id": str(chatting.bench.agent.id), "question": "Wie viele?"}
    await chatting.ask("Frag Ava", call("ask_agent", ask))
    assert await chatting.run() is None  # waits for Ava


async def test_a_long_answer_of_an_agent_says_that_it_was_cut(chatting: Chatting) -> None:
    ask = {"agent_id": str(chatting.bench.agent.id), "question": "Alles bitte"}
    await chatting.ask("Frag Ava", call("ask_agent", ask))
    assert await chatting.run() is None
    chatting.bench.stub.state.replies.extend(
        [{"content": "wort " * 3000 + "ENDE"}, {"content": "gut"}]
    )
    assert await chatting.run() == StopReason.COMPLETED
    await chatting.settle()
    assert await chatting.run() == StopReason.COMPLETED
    sent = str(chatting.bench.stub.state.log[-1].body["messages"][-1]["content"])
    assert "cut" in sent


async def test_the_admin_pages_of_an_agent_serve_the_assistant(chatting: Chatting) -> None:
    admin = chatting.bench.people.admin
    agent = (await admin.get("/api/admin/assistant")).json()["agent_id"]
    await chatting.ask("Hallo", {"content": "Hallo!"})
    await chatting.run()
    pages = [f"/api/agents/{agent}{path}" for path in ("", "/tools", "/skills", "/spaces")]
    lists = ["/api/runs", f"/api/runs?agent_id={agent}", "/api/ai/budgets", "/api/ai/usage"]
    for path in pages + lists:
        r = await admin.get(path)
        assert r.status_code == 200, (path, r.text)


async def test_the_run_says_whose_answer_it_waits_for(chatting: Chatting) -> None:
    bench = chatting.bench
    ask = {"agent_id": str(bench.agent.id), "question": "Wie viele?"}
    posted = await chatting.ask("Frag Ava", call("ask_agent", ask))
    url = f"/api/runs/{posted['agent_run']['id']}"
    assert (await bench.people.alice.get(url)).json()["asked_agent"] is None
    assert await chatting.run() is None
    waits = (await bench.people.alice.get(url)).json()
    assert (waits["state"], waits["asked_agent"]) == ("waiting", bench.agent.name)
    bench.stub.state.replies.extend([{"content": "Drei."}, {"content": "Drei, sagt Ava."}])
    assert await chatting.run() == StopReason.COMPLETED
    await chatting.settle()
    assert await chatting.run() == StopReason.COMPLETED
    assert (await bench.people.alice.get(url)).json()["asked_agent"] is None


async def test_a_question_that_waits_for_her_release_waits_for_no_agent(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    alice = chatting.bench.people.alice
    members = [(chatting.bench.people.users["alice"], SpaceRole.EDITOR)]
    space = await make_space(name="Zu", members=members)
    page = await new_page(alice, space.id, "Zahlen", content_md="Zwölf.")
    await publish(alice, page)
    ask = {"agent_id": str(chatting.bench.agent.id), "question": "Stimmt zwölf?"}
    posted = await chatting.ask(
        "Lies und frag", call("read_page", {"page_id": page["id"]}), call("ask_agent", ask)
    )
    assert await chatting.run() is None
    waits = (await alice.get(f"/api/runs/{posted['agent_run']['id']}")).json()
    assert (waits["state"], waits["asked_agent"]) == ("waiting", None)
