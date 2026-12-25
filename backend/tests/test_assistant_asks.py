"""The AI chat asks an AI member (`toolbox/asking_agents.py`, `asks.py`)."""

from datetime import timedelta

from sqlalchemy import func, select, update

from app.core.models_base import utcnow
from app.core.permissions import SpaceRole
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.run_models import Run, StopReason
from app.modules.ai.models import AiPolicy
from tests.factories_agents import make_agent
from tests.factories_assistant import Chatting, call, chatting, make_connection
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting"]


def _ask(chatting: Chatting, question: str = "Wie viele Tage Urlaub?") -> dict[str, object]:
    return call("ask_agent", {"agent_id": str(chatting.bench.agent.id), "question": question})


async def _wait(chatting: Chatting) -> None:
    """The chat asks and waits."""
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    assert await chatting.settle() == 0


async def test_the_answer_comes_back_into_the_chat(chatting: Chatting) -> None:
    await _wait(chatting)
    replies = chatting.bench.stub.state.replies
    replies.extend([{"content": "Dreißig Tage."}, {"content": "Ava sagt: dreißig."}])
    assert await chatting.run() == StopReason.COMPLETED  # Ava's run
    assert await chatting.settle() == 1
    assert await chatting.run() == StopReason.COMPLETED
    assert "Dreißig Tage." in chatting.heard()
    assert "Ava sagt: dreißig." in await chatting.said()
    left = await chatting.bench.session.scalar(select(func.count()).select_from(RunAsk))
    assert left == 0


async def test_the_question_stands_in_her_dm_with_the_agent_in_her_name(
    chatting: Chatting,
) -> None:
    await _wait(chatting)
    [asked] = [m for m in await chatting.bench.messages() if "Urlaub" in m["body_md"]]
    assert asked["author"]["id"] == chatting.bench.people.id("alice")
    assert asked["via_token"] == "KI-Chat"


async def test_the_list_names_agents_never_the_chat_itself(chatting: Chatting) -> None:
    await chatting.ask("Wer da?", call("list_agents", {}), {"content": "Ava."})
    await chatting.run()
    result = chatting.bench.stub.state.log[-1].body["messages"][-1]["content"]
    assert str(chatting.bench.agent.id) in result and "KI-Chat" not in result


async def _outcome(chatting: Chatting) -> str:
    """The chat goes on; what the call told the model."""
    chatting.bench.stub.state.replies.append({"content": "Weiter."})
    assert await chatting.run() == StopReason.COMPLETED
    return str(chatting.bench.stub.state.log[-1].body["messages"][-1]["content"])


async def test_an_agent_that_needs_the_person_does_not_hold_up_the_chat(
    chatting: Chatting,
) -> None:
    await _wait(chatting)
    chatting.bench.stub.state.replies.append(call("ask_user", {"question": "Welches Jahr?"}))
    assert await chatting.run() is None
    assert await chatting.settle() == 1
    assert "needs the person herself" in await _outcome(chatting)


async def test_a_cancelled_or_failed_agent_is_said(chatting: Chatting) -> None:
    await _wait(chatting)
    asked = await chatting.bench.session.scalar(select(RunAsk.asked_run_id))
    r = await chatting.bench.people.alice.post(f"/api/runs/{asked}/cancel")
    assert r.status_code in (200, 202, 204), r.text
    assert await chatting.settle() == 1
    assert "did not finish" in await _outcome(chatting)


async def test_an_agent_paused_meanwhile_is_said(chatting: Chatting) -> None:
    await _wait(chatting)
    agent, admin = chatting.bench.agent, chatting.bench.people.admin
    r = await admin.patch(
        f"/api/agents/{agent.id}", json={"status": "paused", "version": agent.version}
    )
    assert r.status_code == 200, r.text
    assert await chatting.run() not in (None, StopReason.COMPLETED)
    assert await chatting.settle() == 1
    assert "did not finish" in await _outcome(chatting)


async def test_a_slow_agent_is_not_waited_for_for_ever(chatting: Chatting) -> None:
    await _wait(chatting)
    session = chatting.bench.session
    # Ava's run is out of the way of the next claim, still under way.
    asked = await session.scalar(select(RunAsk.asked_run_id))
    await session.execute(
        update(Run)
        .where(Run.id == asked)
        .values(state="running", lease_until=utcnow() + timedelta(hours=1))
    )
    await session.execute(update(RunAsk).values(expires_at=utcnow() - timedelta(seconds=1)))
    assert await chatting.settle() == 1
    assert "still working" in await _outcome(chatting)


async def test_an_agent_at_work_there_is_not_asked(chatting: Chatting) -> None:
    await chatting.bench.say("Eine andere Frage")
    session = chatting.bench.session
    await session.execute(
        update(Run).values(state="running", lease_until=utcnow() + timedelta(hours=1))
    )
    await chatting.ask("Frag Ava", _ask(chatting), {"content": "Später."})
    assert await chatting.run() == StopReason.COMPLETED
    assert "Nothing was sent" in chatting.heard()
    assert await session.scalar(select(func.count()).select_from(RunAsk)) == 0


async def test_what_the_chat_read_goes_to_no_model_the_space_excludes(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """The chat runs on a local model, Ava on an outside one: a space for local models."""
    bench = chatting.bench
    alice = bench.people.alice
    space = await make_space(members=[(bench.people.users["alice"], SpaceRole.EDITOR)])
    page = await publish(alice, await new_page(alice, space.id, "Gehälter", content_md="Viel."))
    space.ai_policy, space.allowed_locations = AiPolicy.RESTRICTED, ["local"]
    away = await make_connection(bench.people.admin, bench.stub, name="Fern")
    await bench.locate("local")
    ferne = await make_agent(bench.session, bench.people, away["id"], name="Ferne")
    await chatting.ask(
        "Lies und frag",
        call("read_page", {"page_id": page["id"]}),
        call("ask_agent", {"agent_id": str(ferne.id), "question": "Was heißt viel?"}),
        {"content": "Das geht nicht."},
    )
    assert await chatting.run() == StopReason.COMPLETED
    assert "Viel." in chatting.heard() and "Not allowed" in chatting.heard()


async def test_no_other_agent_can_be_given_the_two_tools(chatting: Chatting) -> None:
    admin, agent = chatting.bench.people.admin, chatting.bench.agent
    path = f"/api/agents/{agent.id}/tools"
    now = (await admin.get(path)).json()
    assert "ask_agent" not in str(now)
    body = {"tools": [{"tool": "ask_agent", "policy": "allow"}], "version": now["version"]}
    assert (await admin.put(path, json=body)).status_code == 422
