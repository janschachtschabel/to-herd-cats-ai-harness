"""Second re-check of M10 task 18 (RC18-1's fix): an earlier answer carries what its
run read into the runs it reaches. Two places where that does not hold as documented:

- RC2-18-1: the memory pages a run is given at its take-up are read by it
  (`executor._prepare`: `journal.reads.spaces |= briefed.spaces`) but stand in no
  journal event, so `PastRunRepository.policy_spaces` does not know them and the
  run's answer carries nothing of them.
- RC2-18-2: `read_conversation` takes the run of a deleted answer too, so the
  documented way out (delete the answer) does not work once the model reads the
  conversation.
"""

import pytest
from sqlalchemy import select

from app.core.models_base import utcnow
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.ai.models import AiPolicy
from app.modules.messaging.models import Message, MessageKind
from app.modules.spaces.models import Space
from tests.factories_agents import Bench
from tests.factories_spaces import MakeSpace
from tests.factories_tools import tool_context
from tests.factories_writing import Work, alone_in
from tests.test_agent_memory import remember
from tests.test_run_policy import SECRET, call, space_with_page


@pytest.fixture
async def work(work: Work) -> Work:
    await alone_in(work)  # memory of her DM alone with the agent may live there
    return work


def _sent_since(bench: Bench, start: int) -> str:
    return "\n".join(r.text for r in bench.stub.state.log[start:])


async def test_a_page_read_by_a_tool_blocks_the_next_run_once_its_space_is_stricter(
    bench: Bench, make_space: MakeSpace
) -> None:
    """The control (passes): what the fix promises, for a page read with a tool."""
    await bench.locate("local")
    space, page = await space_with_page(bench, make_space, AiPolicy.RESTRICTED, ["eu", "local"])
    bench.stub.state.replies.extend(
        [call("read_page", page_id=page["id"]), {"content": f"Es ist {SECRET}."}]
    )
    await bench.say("Was steht da?")
    assert await bench.run_next() == StopReason.COMPLETED
    space.allowed_locations = ["eu"]
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.append({"content": "Gern."})
    await bench.say("Danke")
    assert await bench.run_next() == StopReason.POLICY_BLOCKED
    assert SECRET not in _sent_since(bench, start)


async def test_memory_given_to_a_run_blocks_the_next_run_once_its_space_is_stricter(
    work: Work,
) -> None:
    """RC2-18-1: run 1 is given its memory page of Werkstatt and answers with its
    words. Werkstatt then stops allowing the connection's location. Run 2 is no longer
    given the memory, but its history holds run 1's answer: it must end
    `policy_blocked` like the page's case above, and the words must not be sent."""
    bench = work.bench
    await bench.locate("local")
    await remember(await tool_context(bench), work.space.id, f"Merke: {SECRET}.")
    bench.stub.state.replies.append({"content": f"Ich weiss: {SECRET}."})
    await bench.say("Was weisst du?")
    assert await bench.run_next() == StopReason.COMPLETED
    assert SECRET in _sent_since(bench, 0)  # run 1 was given the memory
    work.space.ai_policy = AiPolicy.RESTRICTED
    work.space.allowed_locations = ["eu"]
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.append({"content": "Gern."})
    await bench.say("Danke")
    outcome = await bench.run_next()
    assert SECRET not in _sent_since(bench, start)
    assert outcome == StopReason.POLICY_BLOCKED


async def _answered_from_a_page(bench: Bench, make_space: MakeSpace) -> tuple[Space, Message]:
    await bench.locate("local")
    space, page = await space_with_page(bench, make_space, AiPolicy.RESTRICTED, ["eu", "local"])
    bench.stub.state.replies.extend(
        [call("read_page", page_id=page["id"]), {"content": f"Es ist {SECRET}."}]
    )
    await bench.say("Was steht da?")
    assert await bench.run_next() == StopReason.COMPLETED
    answer = await bench.session.scalar(select(Message).where(Message.kind == MessageKind.AGENT))
    assert answer is not None and SECRET in answer.body_md
    return space, answer


async def test_a_deleted_answer_carries_nothing_through_read_conversation(
    bench: Bench, make_space: MakeSpace
) -> None:
    """RC2-18-2: the documented way out. Run 1 read a page; its space becomes
    stricter; the answer is deleted (as `MessageService.delete` leaves it). The
    history window leaves it out, and `read_conversation` shows it as "(deleted)":
    no text of the space is left, so the run must go on."""
    space, answer = await _answered_from_a_page(bench, make_space)
    answer.deleted_at = utcnow()
    answer.body_md = ""
    space.allowed_locations = ["eu"]
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.extend([call("read_conversation"), {"content": "Nichts mehr."}])
    await bench.say("Lies nach")
    outcome = await bench.run_next()
    assert SECRET not in _sent_since(bench, start)
    stmt = select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL).order_by(RunEvent.id)
    read = list(await bench.session.scalars(stmt))[-1]
    assert read.content["name"] == "read_conversation" and "(deleted)" in read.content["text"]
    assert outcome == StopReason.COMPLETED


async def test_the_person_can_delete_the_answer_that_blocks_her_runs(
    bench: Bench, make_space: MakeSpace
) -> None:
    """RC2-18-3: `docs/AGENTEN.md` names deleting the answer as the way out of
    `policy_blocked`. In her DM with the agent she is not the answer's author and a DM
    has no moderator, so she cannot (403 `message.not_author`); alone with the agent
    "Neu beginnen" is left, in a DM of several people nothing is."""
    _, answer = await _answered_from_a_page(bench, make_space)
    r = await bench.people.alice.delete(f"/api/messages/{answer.id}")
    assert r.status_code == 204, r.text
