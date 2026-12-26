"""What an asked agent's answer brings the chat, and a question that needed a release
(the review's findings 1, 2 and 7 on the AI chat)."""

import pytest
from sqlalchemy import func, select

from app.core.permissions import SpaceRole
from app.modules.agents.approvals.models import Approval, ApprovalOutcome
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.run_models import Run, StopReason
from tests.factories_agents import Bench
from tests.factories_assistant import Chatting, call, chatting
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting"]


def _ask(chatting: Chatting) -> dict[str, object]:
    return call("ask_agent", {"agent_id": str(chatting.bench.agent.id), "question": "Codewort?"})


async def _asks(bench: Bench) -> int:
    return await bench.session.scalar(select(func.count()).select_from(RunAsk)) or 0


def _told(chatting: Chatting) -> str:
    return str(chatting.bench.stub.state.log[-1].body["messages"][-1]["content"])


async def test_what_the_agent_read_goes_nowhere_its_readers_may_not_see(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    bench = chatting.bench
    alice, users = bench.people.alice, bench.people.users
    secret = await make_space(members=[(users["alice"], SpaceRole.EDITOR)])
    both = [(users["alice"], SpaceRole.EDITOR), (users["bob"], SpaceRole.EDITOR)]
    team = await make_space(members=both)
    draft = await new_page(alice, secret.id, "Geheim", content_md="Codewort Falke.")
    page = await publish(alice, draft)
    await bench.join(secret)
    await chatting.set(areas={"tickets": "write"})
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    replies = bench.stub.state.replies
    replies.extend([call("read_page", {"page_id": page["id"]}), {"content": "Falke."}])
    assert await chatting.run() == StopReason.COMPLETED
    assert await chatting.settle() == 1
    replies.extend(
        [call("create_ticket", {"space_id": str(team.id), "title": "Falke"}), {"content": "Nein."}]
    )
    assert await chatting.run() == StopReason.COMPLETED
    assert "may not be shown" in _told(chatting)
    seen = await bench.people.clients["bob"].get(f"/api/tickets?space_id={team.id}")
    assert seen.status_code == 200 and "Falke" not in seen.text


@pytest.mark.parametrize("published", [False, True], ids=["a draft", "a closed space"])
async def test_a_question_after_closed_reading_waits_for_her(
    chatting: Chatting, make_space: MakeSpace, published: bool
) -> None:
    """The asked agent's run knows nothing of what the chat read, so the question goes out
    only as something she says herself."""
    bench = chatting.bench
    alice = bench.people.alice
    secret = await make_space(members=[(bench.people.users["alice"], SpaceRole.EDITOR)])
    page = await new_page(alice, secret.id, "Geheim", content_md="Codewort Falke.")
    if published:
        await publish(alice, page)
    replies = bench.stub.state.replies
    replies.append(call("read_page", {"page_id": page["id"]}))
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    assert await _asks(bench) == 0
    [approval] = await bench.session.scalars(select(Approval))
    decided = {"decision": "approve", "version": approval.version}
    r = await alice.post(f"/api/approvals/{approval.id}/decide", json=decided)
    assert r.status_code == 200, r.text
    assert await chatting.run() is None
    assert await _asks(bench) == 1


async def _released_question(chatting: Chatting) -> None:
    """`ask_agent` asks for a release; released, the question goes out and is waited for."""
    bench = chatting.bench
    agent_id = (await bench.people.admin.get("/api/admin/assistant")).json()["agent_id"]
    path = f"/api/agents/{agent_id}/tools"
    version = (await bench.people.admin.get(path)).json()["version"]
    body = {"version": version, "tools": [{"tool": "ask_agent", "policy": "confirm"}]}
    assert (await bench.people.admin.put(path, json=body)).status_code == 200
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    [approval] = await bench.session.scalars(select(Approval))
    decided = {"decision": "approve", "version": approval.version}
    r = await bench.people.alice.post(f"/api/approvals/{approval.id}/decide", json=decided)
    assert r.status_code == 200, r.text
    assert await chatting.run() is None
    assert await _asks(bench) == 1


async def test_a_released_question_brings_its_answer_and_is_asked_once(
    chatting: Chatting,
) -> None:
    await _released_question(chatting)
    bench = chatting.bench
    bench.stub.state.replies.append({"content": "Dreißig Tage."})
    assert await chatting.run() == StopReason.COMPLETED
    assert await chatting.settle() == 1
    bench.stub.state.replies.append(call("ask_user", {"question": "Und?"}))
    assert await chatting.run() is None  # now it waits for her, no longer for Ava
    assert "Dreißig Tage." in _told(chatting)
    assert await _asks(bench) == 0
    assert await chatting.settle() == 0
    [approval] = await bench.session.scalars(select(Approval))
    await bench.session.refresh(approval)
    assert approval.outcome == ApprovalOutcome.RAN
    assert len([m for m in await bench.messages() if m["body_md"] == "Codewort?"]) == 1


async def test_a_question_left_over_never_wakes_a_run_that_waits_for_her(
    chatting: Chatting,
) -> None:
    """As after a call whose coming back timed out: the journal holds its result."""
    bench = chatting.bench
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    [ask] = await bench.session.scalars(select(RunAsk))
    left = {c.key: getattr(ask, c.key) for c in RunAsk.__table__.columns}
    bench.stub.state.replies.append({"content": "Dreißig."})
    assert await chatting.run() == StopReason.COMPLETED
    assert await chatting.settle() == 1
    bench.stub.state.replies.append(call("ask_user", {"question": "Und?"}))
    assert await chatting.run() is None
    assert await _asks(bench) == 0
    bench.session.expunge_all()
    bench.session.add(RunAsk(**left))
    await bench.session.flush()
    assert await chatting.settle() == 0


async def test_a_run_that_ends_leaves_no_question(chatting: Chatting) -> None:
    bench = chatting.bench
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    asking = await bench.session.scalar(select(RunAsk.run_id))
    run = await bench.session.get_one(Run, asking)
    r = await bench.people.alice.post(f"/api/runs/{run.id}/cancel")
    assert r.status_code < 300, r.text
    assert await _asks(bench) == 0


async def test_agents_switched_off_meanwhile_leave_no_question_that_wakes(
    chatting: Chatting,
) -> None:
    bench = chatting.bench
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    bench.stub.state.replies.append({"content": "Dreißig."})
    assert await chatting.run() == StopReason.COMPLETED
    await chatting.set(areas={"agents": "off"})
    assert await chatting.settle() == 1
    bench.stub.state.replies.append(call("ask_user", {"question": "Und?"}))
    assert await chatting.run() is None
    assert await _asks(bench) == 0
    assert await chatting.settle() == 0


async def test_an_answer_from_a_page_locked_since_is_kept_back_and_the_chat_goes_on(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    bench = chatting.bench
    alice = bench.people.alice
    space = await make_space(members=[(bench.people.users["alice"], SpaceRole.ADMIN)])
    page = await publish(alice, await new_page(alice, space.id, "Geheim", content_md="Falke."))
    await bench.join(space)
    await chatting.ask("Frag Ava", _ask(chatting))
    assert await chatting.run() is None
    replies = bench.stub.state.replies
    replies.extend([call("read_page", {"page_id": page["id"]}), {"content": "Falke."}])
    assert await chatting.run() == StopReason.COMPLETED
    lock = {"version": page["version"], "no_ai": True}
    assert (await alice.put(f"/api/pages/{page['id']}/ai-lock", json=lock)).status_code == 200
    assert await chatting.settle() == 1
    replies.append({"content": "Weiter."})
    assert await chatting.run() == StopReason.COMPLETED
    assert "Falke" not in _told(chatting)
