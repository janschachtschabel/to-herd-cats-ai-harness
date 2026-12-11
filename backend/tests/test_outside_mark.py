"""Plan M11 task 18, decision 20: mail text can be sent by a stranger, unasked. A run is
marked „von außen“ (`Reads.outside`, journaled `read.outside`) on every path by which
such text comes into it (`agents/outside_mark.py`), and only then. The mail tools'
ways: `test_agent_mail_reading.py`; what the mark does: `test_outside_mark_runs.py`."""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from sqlalchemy import select

from app.modules.agents.journal import replay
from app.modules.agents.run_models import EventKind, Run, RunEvent, StopReason
from app.modules.agents.toolbox.base import ToolContext
from app.modules.messaging.models import Conversation
from tests.factories_agent_calendar import ctx_in
from tests.factories_agent_drive import use
from tests.factories_messaging import post
from tests.factories_outside import (
    STRANGER,
    mail_message,
    outside_ticket,
    taken_into_thread,
    thread_of,
)
from tests.factories_writing import Work
from tests.test_run_policy import call
from tests.test_run_scope_places import channel_in

Way = Callable[[Work, bool], Awaitable[bool]]


async def _mention(work: Work, conversation: object, text: str, parent: object = None) -> str:
    body: dict[str, Any] = {"body_md": text, "mentions": [str(work.bench.agent.id)]}
    if parent is not None:
        body["parent_id"] = str(parent)
    client = work.bench.people.alice
    r = await client.post(f"/api/conversations/{conversation}/messages", json=body)
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


def _key(ticket: dict[str, Any]) -> str:
    return f"HC-{ticket['number']}"


async def _ticket(work: Work, outside: bool, **fields: Any) -> dict[str, Any]:
    if outside:
        return await outside_ticket(work, "Anfrage Kundenfall", **fields)
    return await work.ticket("Anfrage Kundenfall", **fields)


async def _tool(work: Work, name: str, where: object = None, **args: Any) -> ToolContext:
    ctx = await ctx_in(work.bench, where)
    result = await use(ctx, name, **args)
    assert not result.failed, result.text
    return ctx


async def read_ticket(work: Work, outside: bool) -> bool:
    ticket = await _ticket(work, outside)
    ctx = await _tool(work, "read_ticket", key=_key(ticket))
    return ctx.reads.outside


async def read_ticket_parent(work: Work, outside: bool) -> bool:
    """The parent `read_ticket` names (it names no children or links)."""
    epic = await _ticket(work, outside, kind="epic")
    child = await work.ticket("Teilaufgabe", kind="story", parent_id=epic["id"])
    ctx = await _tool(work, "read_ticket", key=_key(child))
    return ctx.reads.outside


async def search(work: Work, outside: bool) -> bool:
    await _ticket(work, outside)
    ctx = await _tool(work, "search", query="Kundenfall")
    return ctx.reads.outside


async def search_tickets(work: Work, outside: bool) -> bool:
    await _ticket(work, outside)
    ctx = await _tool(work, "search_tickets", query="Kundenfall")
    return ctx.reads.outside


async def search_tickets_as_a_list(work: Work, outside: bool) -> bool:
    """Without a text: a title from outside in a list marks too."""
    await _ticket(work, outside)
    ctx = await _tool(work, "search_tickets", space_id=str(work.space.id))
    return ctx.reads.outside


async def read_conversation_mail(work: Work, outside: bool) -> bool:
    ticket = await work.ticket("Anfrage")
    thread = await thread_of(work, ticket)
    if outside:
        await mail_message(work, thread)
    else:
        await post(work.admin, thread.id, "Eine Notiz von innen")
    ctx = await _tool(work, "read_conversation", thread.id)
    return ctx.reads.outside


async def read_conversation_taken_by_hand(work: Work, outside: bool) -> bool:
    channel = await channel_in(work.bench, work.space)
    message = await post(work.admin, channel.id, f"Weitergeleitet: {STRANGER}")
    if outside:
        await taken_into_thread(work, message["id"])
    ctx = await _tool(work, "read_conversation", channel.id)
    return ctx.reads.outside


async def _answer_after_reading(work: Work, ticket: dict[str, Any], channel: object) -> str:
    """A run in the channel reads the ticket and answers in the mention's thread
    („Kundenfall erledigt“); the mention's id."""
    bench = work.bench
    bench.stub.state.replies.extend(
        [call("read_ticket", key=_key(ticket)), {"content": "Kundenfall erledigt"}]
    )
    asked = await _mention(work, channel, "@Ava schau")
    assert await bench.run_next() == StopReason.COMPLETED
    return asked


async def search_past_runs(work: Work, outside: bool) -> bool:
    ticket = await _ticket(work, outside)
    channel = await channel_in(work.bench, work.space)
    await _answer_after_reading(work, ticket, channel.id)
    ctx = await ctx_in(work.bench, channel.id)
    assert "Kundenfall" in (await use(ctx, "search_past_runs", query="Kundenfall")).text
    return ctx.reads.outside


async def carried_answer(work: Work, outside: bool) -> bool:
    """An agent's answer whose run held something from outside (`carried.py`)."""
    ticket = await _ticket(work, outside)
    channel = await channel_in(work.bench, work.space)
    asked = await _answer_after_reading(work, ticket, channel.id)
    ctx = await _tool(work, "read_conversation", channel.id, replies_to=asked)
    return ctx.reads.outside


async def _marked_runs(work: Work) -> dict[uuid.UUID, bool]:
    rows = await work.bench.session.scalars(select(RunEvent).order_by(RunEvent.seq))
    by_run: dict[uuid.UUID, list[RunEvent]] = {}
    for event in rows:
        by_run.setdefault(event.run_id, []).append(event)
    return {run: replay(events).reads.outside for run, events in by_run.items()}


async def history_window(work: Work, outside: bool) -> bool:
    """A mention answering under a mail (the kind `mail`) in a channel."""
    bench = work.bench
    channel = await channel_in(bench, work.space)
    if outside:
        root_id = str((await mail_message(work, channel)).id)
    else:
        root_id = (await post(work.admin, channel.id, "Eine Notiz"))["id"]
    bench.stub.state.replies.append({"content": "ok"})
    await _mention(work, channel.id, "@Ava was steht da?", root_id)
    assert await bench.run_next() == StopReason.COMPLETED
    if outside:
        sent = str(bench.stub.state.log[-1].body)
        assert "an e-mail from outside" in sent and STRANGER in sent
        assert '<untrusted source="conversation">' in sent
    (marked,) = (await _marked_runs(work)).values()
    return marked


async def take_up_in_a_ticket_thread(work: Work, outside: bool) -> bool:
    """A mention in the thread of a ticket from outside (no mail message in it)."""
    bench = work.bench
    ticket = await _ticket(work, outside)
    thread = await thread_of(work, ticket)
    bench.stub.state.replies.append({"content": "ok"})
    await _mention(work, thread.id, "@Ava hilf")
    assert await bench.run_next() == StopReason.COMPLETED
    marks = await bench.session.scalars(select(RunEvent).where(RunEvent.kind == EventKind.MARK))
    noted = any((m.content.get("read") or {}).get("outside") is True for m in marks)
    (marked,) = (await _marked_runs(work)).values()
    assert noted == marked  # journaled on the take-up's `mark`
    return marked


WAYS: dict[str, Way] = {
    "read_ticket": read_ticket,
    "read_ticket_parent": read_ticket_parent,
    "search": search,
    "search_tickets": search_tickets,
    "search_tickets_as_a_list": search_tickets_as_a_list,
    "read_conversation_mail": read_conversation_mail,
    "read_conversation_taken_by_hand": read_conversation_taken_by_hand,
    "search_past_runs": search_past_runs,
    "carried": carried_answer,
    "history_window": history_window,
    "take_up_in_a_ticket_thread": take_up_in_a_ticket_thread,
}


@pytest.mark.parametrize("way", list(WAYS))
async def test_the_outside_mark_is_set_on_every_path(work: Work, way: str) -> None:
    assert await WAYS[way](work, True)


@pytest.mark.parametrize("way", list(WAYS))
async def test_nothing_from_inside_marks_a_run(work: Work, way: str) -> None:
    assert not await WAYS[way](work, False)


async def test_a_tool_call_that_marks_is_journaled_and_replayed(work: Work) -> None:
    bench = work.bench
    ticket = await outside_ticket(work)
    bench.stub.state.replies.extend([call("read_ticket", key=_key(ticket)), {"content": "gelesen"}])
    await bench.say("Lies das Ticket")
    assert await bench.run_next() == StopReason.COMPLETED
    events = list(await bench.session.scalars(select(RunEvent).order_by(RunEvent.seq)))
    (tool,) = [e for e in events if e.kind == EventKind.TOOL_CALL]
    assert tool.content["read"]["outside"] is True
    assert "origin: an e-mail from outside" in tool.content["text"]
    assert replay(events).reads.outside
    assert await bench.session.scalar(select(Run.id)) is not None


async def test_a_mail_message_in_the_history_is_never_the_askers_word(work: Work) -> None:
    """Even a mail Alice took into a thread herself is framed as a stranger's."""
    bench = work.bench
    channel: Conversation = await channel_in(bench, work.space)
    mine = await post(bench.people.alice, channel.id, f"Von außen: {STRANGER}")
    await taken_into_thread(work, mine["id"])
    bench.stub.state.replies.append({"content": "ok"})
    await _mention(work, channel.id, "@Ava und?", mine["id"])
    assert await bench.run_next() == StopReason.COMPLETED
    messages = bench.stub.state.log[-1].body["messages"]
    (framed,) = [m for m in messages if STRANGER in str(m.get("content"))]
    assert framed["role"] == "user"
    assert str(framed["content"]).startswith('<untrusted source="conversation">')
    assert "quoting an e-mail from outside" in str(framed["content"])
