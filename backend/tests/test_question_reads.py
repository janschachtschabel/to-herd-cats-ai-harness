"""What a chat had read goes with the question it asks an AI member (`agents/told.py`):
every run that is given the question is judged as if it had read that itself, whatever
became of the chat; in the ordinary case the agent simply answers."""

from typing import Any

import pytest
from sqlalchemy import delete, select, update

from app.core.permissions import SpaceRole
from app.modules.agents.approvals.models import Approval
from app.modules.agents.ask_models import QuestionReads
from app.modules.agents.models import Agent
from app.modules.agents.run_models import EventKind, Run, RunEvent, RunState, StopReason
from app.modules.messaging.models import Message
from app.modules.spaces.models import AiPolicy, Space, SpaceKind
from app.modules.wiki.models import Page
from tests.factories_agents import Bench
from tests.factories_assistant import CHATS, Chatting, call, chatting, set_up
from tests.factories_commissioning import Commissioning
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting"]

SECRET = "Der Preis ist 4711."


async def _asked(
    bench: Bench, make_space: MakeSpace, chat: str, kind: SpaceKind = SpaceKind.OPEN
) -> tuple[Space, dict[str, Any]]:
    """The chat (a local model) reads a page of a space kept for local models and repeats
    it to Ava (the same model); of an open space nobody is asked for a release."""
    alice = bench.people.alice
    members = [(bench.people.users["alice"], SpaceRole.EDITOR)]
    space = await make_space(kind, "Preise", members)
    page = await publish(alice, await new_page(alice, space.id, "Preise", content_md=SECRET))
    space.ai_policy, space.allowed_locations = AiPolicy.RESTRICTED, ["local"]
    await bench.locate("local")
    question = {"agent_id": str(bench.agent.id), "question": f"{SECRET} Gut?"}
    bench.stub.state.replies.extend(
        [call("read_page", {"page_id": page["id"]}), call("ask_agent", question)]
    )
    await bench.say("Lies und frag Ava", dm=chat)
    assert await bench.run_next() is None
    return space, page


async def _close(bench: Bench, space: Space) -> None:
    space.ai_policy, space.allowed_locations = AiPolicy.NONE, []
    await bench.session.flush()


async def _open(bench: Bench, space: Space) -> None:
    space.ai_policy, space.allowed_locations = AiPolicy.RESTRICTED, ["local"]
    await bench.session.flush()


async def _run(bench: Bench, *replies: dict[str, Any]) -> tuple[StopReason | None, str]:
    """The next run with these answers of the model; what the model was sent."""
    before = len(bench.stub.state.log)
    bench.stub.state.replies.clear()
    bench.stub.state.replies.extend(replies)
    stop = await bench.run_next()
    return stop, " ".join(str(entry.body) for entry in bench.stub.state.log[before:])


async def _release(bench: Bench) -> None:
    [approval] = await bench.session.scalars(select(Approval))
    decided = {"decision": "approve", "version": approval.version}
    r = await bench.people.alice.post(f"/api/approvals/{approval.id}/decide", json=decided)
    assert r.status_code == 200, r.text
    assert await bench.run_next() is None  # the question is out


@pytest.mark.parametrize("reads_open", [True, False])
async def test_in_the_ordinary_case_the_agent_answers(
    chatting: Chatting, make_space: MakeSpace, reads_open: bool
) -> None:
    """Also one that reads no open space itself: the chat told it."""
    bench = chatting.bench
    await _asked(bench, make_space, chatting.chat)
    await bench.session.execute(
        update(Agent).where(Agent.id == bench.agent.id).values(reads_open_spaces=reads_open)
    )
    stop, sent = await _run(bench, {"content": "Ja, gut."})
    assert stop == StopReason.COMPLETED and SECRET in sent
    assert await chatting.settle() == 1
    stop, sent = await _run(bench, {"content": "Ava sagt ja."})
    assert stop == StopReason.COMPLETED and "Ja, gut." in sent


@pytest.mark.parametrize("since", ["policy", "connection", "page", "trash"])
async def test_the_question_stops_at_what_was_closed_since(
    chatting: Chatting, make_space: MakeSpace, since: str
) -> None:
    bench = chatting.bench
    space, page = await _asked(bench, make_space, chatting.chat)
    if since == "policy":
        await _close(bench, space)
    elif since == "connection":
        await bench.locate("external")
    elif since == "page":
        await bench.session.execute(update(Page).where(Page.id == page["id"]).values(no_ai=True))
    else:
        url = f"/api/pages/{page['id']}/trash"
        r = await bench.people.admin.post(url, json={"version": page["version"]})
        assert r.status_code < 300, r.text
    assert await _run(bench, {"content": "Ja."}) == (StopReason.POLICY_BLOCKED, "")


async def test_it_stops_too_once_the_chat_is_deleted(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    bench, alice = chatting.bench, chatting.bench.people.alice
    space, _ = await _asked(bench, make_space, chatting.chat)
    waiting = await bench.session.scalar(select(Run.id).where(Run.state == RunState.WAITING))
    assert (await alice.post(f"/api/runs/{waiting}/cancel")).status_code < 300
    r = await alice.delete(f"{CHATS}/{chatting.chat}")
    assert r.status_code == 204, r.text
    await _close(bench, space)
    assert await _run(bench, {"content": "Ja."}) == (StopReason.POLICY_BLOCKED, "")


async def test_a_later_run_is_not_given_a_question_closed_since(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """Though the run it asked for never ran: neither its history nor what it reads of the
    conversation holds the question, and the agent answers what it is asked now."""
    bench, alice = chatting.bench, chatting.bench.people.alice
    space, _ = await _asked(bench, make_space, chatting.chat)
    queued = await bench.session.scalar(select(Run.id).where(Run.state == RunState.QUEUED))
    assert (await alice.post(f"/api/runs/{queued}/cancel")).status_code < 300
    await _close(bench, space)
    await bench.say("Was stand hier?")
    reading = call("read_conversation", {})
    stop, sent = await _run(bench, reading, {"content": "Nichts."})
    assert stop == StopReason.COMPLETED and SECRET not in sent
    assert "1 earlier messages left out" in sent


@pytest.mark.parametrize("way", ["history", "read_conversation", "search_past_runs"])
async def test_a_later_run_carries_what_stands_behind_the_question(
    chatting: Chatting, make_space: MakeSpace, way: str
) -> None:
    """Given while all was open, it counts for the later run, and for the runs that are
    given that run's answer."""
    bench = chatting.bench
    space, _ = await _asked(bench, make_space, chatting.chat)
    assert (await _run(bench, {"content": f"Gewiss: {SECRET}"}))[0] == StopReason.COMPLETED
    posted = await bench.say("Was stand hier?")
    calls = {
        "history": [],
        "read_conversation": [call("read_conversation", {})],
        "search_past_runs": [call("search_past_runs", {"query": "Preis"})],
    }[way]
    stop, sent = await _run(bench, *calls, {"content": f"Hier: {SECRET}"})
    assert stop == StopReason.COMPLETED and SECRET in sent
    noted = [
        event.content.get("read", {})
        for event in await bench.session.scalars(
            select(RunEvent).where(RunEvent.run_id == posted["agent_run"]["id"])
        )
        if event.kind in (EventKind.MARK, EventKind.TOOL_CALL)
    ]
    assert any(read.get("told") for read in noted)
    assert any(str(space.id) in read.get("own_spaces", []) for read in noted)
    await _close(bench, space)
    await bench.say("Und jetzt?")
    stop, sent = await _run(bench, *calls, {"content": "Nichts."})
    assert stop == StopReason.COMPLETED and SECRET not in sent
    await _open(bench, space)
    await bench.say("Und wieder?")
    assert SECRET in (await _run(bench, {"content": "Doch."}))[1]


async def test_a_released_question_is_hers_but_the_policy_stands_above_it(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """Of a closed space the question waits for her release. Released, its words are what
    she says herself: Ava may write them where others read. The space's policy still
    holds, as for everything else that was released."""
    bench = chatting.bench
    users = bench.people.users
    both = [(users["alice"], SpaceRole.EDITOR), (users["bob"], SpaceRole.EDITOR)]
    team = await make_space(members=both)
    await bench.join(team, SpaceRole.EDITOR)
    space, _ = await _asked(bench, make_space, chatting.chat, SpaceKind.TEAM)
    await _release(bench)
    [row] = await bench.session.scalars(select(QuestionReads))
    assert row.released and str(space.id) in row.reads["spaces"]
    ticket = call("create_ticket", {"space_id": str(team.id), "title": "Preis"})
    stop, sent = await _run(bench, ticket, {"content": "Angelegt."})
    assert stop == StopReason.COMPLETED and "may not be shown" not in sent
    await _close(bench, space)
    await bench.say("Was stand hier?")
    assert SECRET not in (await _run(bench, {"content": "Nichts."}))[1]


async def test_a_released_question_is_stopped_by_the_policy_before_its_run(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    bench = chatting.bench
    space, _ = await _asked(bench, make_space, chatting.chat, SpaceKind.TEAM)
    await _release(bench)
    await _close(bench, space)
    assert await _run(bench, {"content": "Ja."}) == (StopReason.POLICY_BLOCKED, "")


async def test_an_unreleased_question_is_held_by_the_leak_rule(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """The open space the chat read from was made a closed one since: what Ava writes for
    others is held as if she had read the page herself."""
    bench = chatting.bench
    users = bench.people.users
    both = [(users["alice"], SpaceRole.EDITOR), (users["bob"], SpaceRole.EDITOR)]
    team = await make_space(members=both)
    await bench.join(team, SpaceRole.EDITOR)
    space, _ = await _asked(bench, make_space, chatting.chat)
    space.kind = SpaceKind.TEAM
    await bench.session.flush()
    ticket = call("create_ticket", {"space_id": str(team.id), "title": "Preis"})
    stop, sent = await _run(bench, ticket, {"content": "Nein."})
    assert stop == StopReason.COMPLETED and "may not be shown" in sent


async def test_the_outside_mark_goes_with_the_question(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """A stranger's words behind the question: Ava's writing waits for a release."""
    bench = chatting.bench
    team = await make_space(members=[(bench.people.users["alice"], SpaceRole.EDITOR)])
    await bench.join(team, SpaceRole.EDITOR)
    await _asked(bench, make_space, chatting.chat)
    [row] = await bench.session.scalars(select(QuestionReads))
    row.reads = {**row.reads, "read": {**row.reads["read"], "outside": True}}
    await bench.session.flush()
    ticket = call("create_ticket", {"space_id": str(team.id), "title": "Preis"})
    assert (await _run(bench, ticket))[0] is None
    [approval] = await bench.session.scalars(select(Approval))
    assert approval.tool == "create_ticket"


async def test_what_is_kept_holds_no_word_and_goes_with_the_message(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    bench = chatting.bench
    await _asked(bench, make_space, chatting.chat)
    [row] = await bench.session.scalars(select(QuestionReads))
    assert "4711" not in str(row.reads) and "Preis" not in str(row.reads)
    await bench.session.execute(delete(Run))
    message = await bench.session.get(Message, row.message_id)
    assert message is not None and SECRET in message.body_md
    await bench.session.delete(message)
    await bench.session.flush()
    bench.session.expire_all()
    assert list(await bench.session.scalars(select(QuestionReads))) == []


async def test_an_answer_resting_on_such_a_question_never_leaves_through_a_token(
    commissioning: Commissioning,
) -> None:
    bench = commissioning.bench
    await set_up(bench)
    chat = (await bench.people.alice.post(CHATS)).json()["id"]
    await _asked(bench, commissioning.make_space, chat)
    await _run(bench, {"content": "Ja."})
    run_id = await commissioning.ask("Was stand hier zuletzt?")
    await _run(bench, {"content": f"Vorhin stand hier: {SECRET}"})
    text = (await commissioning.use("get_agent_run", run_id=run_id))[1]
    assert SECRET not in text and "app" in text
