"""Second re-check of M10 task 18 (RC18-1's fix): an earlier answer carries what its
run read into the runs it reaches.

- RC2-18-1: the memory pages a run is given at its take-up are journaled (its
  take-up's `mark` event, `take_up.py`), so its answer carries their space.
- RC2-18-2: `read_conversation` takes no run of a deleted answer.
- RC2-18-3 (ruling): an answer whose carried spaces the run's policy refuses is left
  out (a count journaled), never ending the run; delete rights stay as they are.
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
    """The control: a page read with a tool; its space then refuses the connection,
    so the next run is given the history without the answer and goes on."""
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
    assert await bench.run_next() == StopReason.COMPLETED
    assert SECRET not in _sent_since(bench, start)
    assert (await _last_mark(bench)).content["left_out"] == 1


async def test_memory_given_to_a_run_blocks_the_next_run_once_its_space_is_stricter(
    work: Work,
) -> None:
    """RC2-18-1: run 1 is given its memory page of Werkstatt and answers with its
    words; its take-up's `mark` event notes Werkstatt. Werkstatt then stops allowing
    the connection's location. Run 2 is no longer given the memory, and its history
    holds run 1's answer: like the page's case above, the answer is left out and the
    words are not sent."""
    bench = work.bench
    await bench.locate("local")
    await remember(await tool_context(bench), work.space.id, f"Merke: {SECRET}.")
    bench.stub.state.replies.append({"content": f"Ich weiss: {SECRET}."})
    await bench.say("Was weisst du?")
    assert await bench.run_next() == StopReason.COMPLETED
    assert SECRET in _sent_since(bench, 0)  # run 1 was given the memory
    assert str(work.space.id) in (await _last_mark(bench)).content["spaces"]
    work.space.ai_policy = AiPolicy.RESTRICTED
    work.space.allowed_locations = ["eu"]
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.append({"content": "Gern."})
    await bench.say("Danke")
    outcome = await bench.run_next()
    assert SECRET not in _sent_since(bench, start)
    assert outcome == StopReason.COMPLETED
    assert (await _last_mark(bench)).content["left_out"] == 1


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


async def test_the_person_needs_not_delete_the_answer(bench: Bench, make_space: MakeSpace) -> None:
    """RC2-18-3, ruled: the way out is automatic. Delete rights stay (she is not the
    author of the agent's answer in her DM: 403 `message.not_author`); once the
    answer's space refuses the connection, the next run leaves it out and goes on."""
    space, answer = await _answered_from_a_page(bench, make_space)
    r = await bench.people.alice.delete(f"/api/messages/{answer.id}")
    assert r.status_code == 403, r.text
    space.allowed_locations = ["eu"]
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.extend([call("read_conversation"), {"content": "Gern."}])
    await bench.say("Danke")
    assert await bench.run_next() == StopReason.COMPLETED
    assert SECRET not in _sent_since(bench, start)
    stmt = select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL).order_by(RunEvent.id)
    read = list(await bench.session.scalars(stmt))[-1]
    assert read.content["attrs"] == {"left_out": "1"}  # a count, never an id


async def _last_mark(bench: Bench) -> RunEvent:
    stmt = select(RunEvent).where(RunEvent.kind == EventKind.MARK).order_by(RunEvent.id)
    marks = list(await bench.session.scalars(stmt))
    assert marks
    return marks[-1]
