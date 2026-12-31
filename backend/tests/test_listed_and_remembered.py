"""What a list named stays accounted for (joint review since 1.4.0, A1 and A2): the spaces
whose channels `list_automations` showed are remembered over a wait, and a page or board
locked since it was listed is named no more by `search_past_runs`."""

import uuid
from typing import Any

from sqlalchemy import update

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.journal import replay
from app.modules.agents.listed import listed
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.step_records import tool_content
from app.modules.agents.toolbox import automation_args, automation_tools, board_tools, past_runs
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.spaces.repository import SpaceRepository
from app.runtime.loop import ToolCall
from tests.factories_agent_drive import tool_events
from tests.factories_boards import new_board
from tests.factories_tools import call, tool_context
from tests.factories_writing import Work, messages_in, set_level
from tests.test_automation_events import _channel
from tests.test_questions import answer

SECRET = "fusion-mit-acme"


async def _setup(work: Work) -> uuid.UUID:
    """A channel of the private space (Alice, the admin and the agent alone read it) and
    one of the workshop, which Bob reads too."""
    bench = work.bench
    alice, bob = bench.people.users["alice"], bench.people.users["bob"]
    alice.time_zone = "Europe/Berlin"
    members = SpaceRepository(bench.session)
    await members.set_member(work.private.id, Principal.user(alice.id), SpaceRole.ADMIN)
    await members.set_member(work.space.id, Principal.user(bob.id), SpaceRole.VIEWER)
    await bench.join(work.private)
    r = await work.admin.post(f"/api/spaces/{work.private.id}/channels", json={"name": SECRET})
    assert r.status_code == 201, r.text
    await set_level(bench, 3)
    return await _channel(work)


# --- a list and a wait -------------------------------------------------------------------------------


async def test_the_replayed_list_leaves_the_same_reads(work: Work) -> None:
    await _setup(work)
    ctx = await tool_context(work.bench)
    args = automation_args.ListAutomationsArgs()
    done = await automation_tools.list_automations(ctx, args)
    assert SECRET in done.text and work.private.id in ctx.reads.spaces
    called = ToolCall("c1", "list_automations", {})
    content = tool_content(1, called, args, done, 1, (set(), set(), set()))
    again = replay([RunEvent(kind=EventKind.TOOL_CALL, seq=1, content=content)])
    assert again.reads.spaces == ctx.reads.spaces


async def _posts(work: Work, channel: uuid.UUID, *before: dict[str, Any]) -> None:
    text = f"Es gibt den Kanal {SECRET}."
    work.bench.stub.state.replies.extend(
        [
            call("list_automations"),
            *before,
            call("post_message", conversation_id=str(channel), text=text),
            {"content": "Fertig."},
        ]
    )
    await work.bench.say("Welche Aufgaben habe ich?")


async def _refused(work: Work, channel: uuid.UUID) -> bool:
    [posted] = [e for e in await tool_events(work.bench) if e["name"] == "post_message"]
    bodies = [m.body_md for m in await messages_in(work.bench.session, channel)]
    return posted["text"] == LEAKS and not any(SECRET in b for b in bodies)


async def test_in_one_go_the_post_is_refused(work: Work) -> None:
    channel = await _setup(work)
    await _posts(work, channel)
    assert await work.bench.run_next() == StopReason.COMPLETED
    assert await _refused(work, channel)


async def test_after_a_wait_the_post_is_refused_too(work: Work) -> None:
    channel, bench = await _setup(work), work.bench
    await _posts(work, channel, call("ask_user", question="Welcher Kanal?"))
    assert await bench.run_next() is None
    [card] = [m for m in await bench.messages() if m["kind"] == "question"]
    question = (await bench.people.alice.get(f"/api/questions/{card['card']['id']}")).json()
    assert (await answer(bench, question, "eingang")).status_code == 200
    assert await bench.run_next() == StopReason.COMPLETED
    assert await _refused(work, channel)


# --- a list and a later lock -------------------------------------------------------------------------------


async def _past(work: Work, tool: str, word: str) -> str:
    ctx = await tool_context(work.bench)
    args = past_runs.SearchPastRunsArgs(query=word)
    text = (await past_runs.search_past_runs(ctx, args)).text
    return text


async def test_a_board_locked_since_is_not_named_by_past_runs(work: Work) -> None:
    board = await new_board(work.admin, work.space.id, "Okapi77")
    work.bench.stub.state.replies.extend([call("list_boards"), {"content": "Eins."}])
    await work.bench.say("Welche Tafeln?")
    assert await work.bench.run_next() == StopReason.COMPLETED
    assert "Okapi77" in await _past(work, "list_boards", "Okapi77")
    await work.bench.session.execute(
        update(board_tools.Board).where(board_tools.Board.id == board["id"]).values(no_ai=True)
    )
    ctx = await tool_context(work.bench)
    listed = await board_tools.list_boards(ctx, board_tools.ListBoardsArgs())
    assert "Okapi77" not in listed.text  # the list itself hides it now
    assert "Okapi77" not in await _past(work, "list_boards", "Okapi77")


async def test_a_page_locked_since_is_not_named_by_past_runs(work: Work) -> None:
    page = await work.page("Okapi77")
    work.bench.stub.state.replies.extend(
        [call("list_tree", space_id=str(work.space.id)), {"content": "Eine."}]
    )
    await work.bench.say("Welche Seiten?")
    assert await work.bench.run_next() == StopReason.COMPLETED
    now = (await work.admin.get(f"/api/pages/{page}")).json()
    body = {"no_ai": True, "version": now["version"]}
    r = await work.admin.put(f"/api/pages/{page}/ai-lock", json=body)
    assert r.status_code == 200, r.text
    assert "Okapi77" not in await _past(work, "list_tree", "Okapi77")


def test_a_list_found_again_is_read_as_the_list_it_was() -> None:
    """`search_past_runs` moves the first line of what it found in; its own result may be
    found by a later run."""
    a, b, c = (uuid.uuid4() for _ in range(3))
    text = f"- run x (tool list_tree):\n  - page id={a} path='a'\n- page id={b} path='b'\n"
    named = listed(text + f"- board id={c} space='S'\nText of page id={uuid.uuid4()} path")
    assert (named.pages, named.boards) == ({a, b}, {c})
