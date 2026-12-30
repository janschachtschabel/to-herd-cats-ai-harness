"""Whiteboards and AI members: `list_boards` and `read_board` give only what the run may read
and AI may see; `suggest_board_notes` puts notes there as suggestions and changes nothing."""

import uuid
from typing import Any

from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from sqlalchemy import select, update

from app.modules.agents.actor import Reads
from app.modules.agents.journal import replay
from app.modules.agents.past_runs_repository import event_reads
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.step_records import tool_content
from app.modules.agents.toolbox import board_suggesting, board_tools
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.writing import LEAKS
from app.modules.ai.models import AiPolicy
from app.modules.boards.arrange import Box
from app.modules.boards.item_models import BoardItem
from app.modules.boards.models import Board, BoardSetting
from app.runtime.loop import ToolCall, ToolResult
from app.runtime.models import wrap_model
from tests.factories_agent_drive import tool_events
from tests.factories_boards import SETTINGS, change, frame, joined, new_board, note
from tests.factories_tools import call, tool_context
from tests.factories_writing import Work, events


async def _board(work: Work, *items: dict[str, Any], space: object = None) -> dict[str, Any]:
    made = await new_board(work.admin, space or work.space.id, "Ideensammlung")
    if items:
        await change(work.admin, made["id"], create=list(items))
    return made


def _read(board: dict[str, Any], part: int = 1) -> board_tools.ReadBoardArgs:
    return board_tools.ReadBoardArgs(board_id=board["id"], part=part)


def _suggest(board: dict[str, Any], *notes: Any, **more: Any) -> board_suggesting.SuggestNotesArgs:
    put = [n if isinstance(n, dict) else {"text": n} for n in notes]
    return board_suggesting.SuggestNotesArgs.model_validate(
        {"board_id": board["id"], "notes": put, **more}
    )


async def _items(work: Work, board: dict[str, Any]) -> list[BoardItem]:
    stmt = (
        select(BoardItem)
        .where(BoardItem.board_id == uuid.UUID(board["id"]))
        .order_by(BoardItem.revision)
        .execution_options(populate_existing=True)
    )
    return list(await work.bench.session.scalars(stmt))


async def test_boards_are_listed_and_read(work: Work) -> None:
    a, b = note("Kaffee"), note("Tee", x=300)
    board = await _board(work, a, b, joined(a, b, "oder"))
    ctx = await tool_context(work.bench)
    listed = await board_tools.list_boards(ctx, board_tools.ListBoardsArgs())
    assert (
        f"- board id={board['id']} space='Werkstatt' title='Ideensammlung' notes=2" in listed.text
    )
    assert ctx.reads.spaces == {work.space.id} and not ctx.reads.boards
    read = await board_tools.read_board(ctx, _read(board))
    assert read.source == "board" and "part 1 of 1" in read.text
    assert f"- note id={a['id']}: Kaffee" in read.text
    assert "- 'Kaffee' → 'Tee': 'oder'" in read.text
    assert ctx.reads.boards == {uuid.UUID(board["id"])}
    beyond = await board_tools.read_board(ctx, _read(board, 2))
    assert beyond.text == "The board has 1 parts."


async def test_a_list_goes_on_after_the_last_one(work: Work) -> None:
    made = [await _board(work) for _ in range(3)]
    for _ in range(50):
        await _board(work)
    ctx = await tool_context(work.bench)
    first = await board_tools.list_boards(ctx, board_tools.ListBoardsArgs())
    assert made[0]["id"] not in first.text
    last = first.text.rsplit("after=", 1)[1].rstrip(")")
    found = first.text
    for _ in range(5):
        more = await board_tools.list_boards(ctx, board_tools.ListBoardsArgs(after=last))
        found += more.text
        if "after=" not in more.text:
            break
        last = more.text.rsplit("after=", 1)[1].rstrip(")")
    assert all(one["id"] in found for one in made) and found.count("- board id=") == 53


async def _nowhere(work: Work, board: dict[str, Any]) -> None:
    ctx = await tool_context(work.bench)
    listed = await board_tools.list_boards(ctx, board_tools.ListBoardsArgs())
    assert board["id"] not in listed.text
    assert (await board_tools.read_board(ctx, _read(board))).text == NOT_FOUND
    put = await board_suggesting.suggest_board_notes(ctx, _suggest(board, "x"))
    assert put.text == NOT_FOUND and put.failed
    assert await board_suggesting.suggest_subjects(ctx, _suggest(board, "x")) is None
    assert not ctx.reads.boards and board["id"] not in str(ctx.reads.spaces)


async def test_a_locked_board_is_not_there(work: Work) -> None:
    board = await _board(work, note())
    body = {"no_ai": True, "version": board["version"]}
    r = await work.admin.patch(f"/api/boards/{board['id']}", json=body)
    assert r.status_code == 200, r.text
    await _nowhere(work, board)


async def test_a_deleted_board_is_not_there(work: Work) -> None:
    board = await _board(work, note())
    r = await work.admin.delete(f"/api/boards/{board['id']}", params={"version": board["version"]})
    assert r.status_code == 204, r.text
    await _nowhere(work, board)


async def test_a_board_of_a_space_closed_to_ai_is_not_there(work: Work) -> None:
    board = await _board(work, note())
    work.space.ai_policy = AiPolicy.NONE
    await work.bench.session.flush()
    await _nowhere(work, board)


async def test_a_board_of_a_space_the_run_does_not_read_is_not_there(work: Work) -> None:
    await _nowhere(work, await _board(work, note(), space=work.private.id))


async def test_no_board_is_there_while_whiteboards_are_off(work: Work) -> None:
    board = await _board(work, note())
    version = (await work.admin.get(SETTINGS)).json()["version"]
    r = await work.admin.put(SETTINGS, json={"enabled": False, "version": version})
    assert r.status_code == 200, r.text
    assert await work.bench.session.scalar(select(BoardSetting.enabled)) is False
    await _nowhere(work, board)


async def test_suggestions_lie_free_name_the_agent_and_change_nothing(work: Work) -> None:
    theme, a = frame("Getränke", w=900), note("Kaffee", x=20, y=40)
    board = await _board(work, theme, a)
    before = await work.admin.get(f"/api/boards/{board['id']}/items")
    ctx = await tool_context(work.bench)
    args = _suggest(
        board,
        "Tee",
        {"text": "Kakao", "color": "pink", "connect_to": a["id"]},
        frame_id=theme["id"],
    )
    done = await board_suggesting.suggest_board_notes(ctx, args)
    assert done.text.startswith("Suggested 2 notes."), done.text
    items = await _items(work, board)
    assert [i.id for i in items[:2]] == [uuid.UUID(theme["id"]), uuid.UUID(a["id"])]
    after = await work.admin.get(f"/api/boards/{board['id']}/items")
    assert after.json()["items"][:2] == before.json()["items"]
    new = items[2:]
    assert [i.kind for i in new] == ["note", "note", "connection"]
    for item in new:
        assert item.suggested and item.run_id == ctx.run.id
        assert (item.author_type, item.author_id) == ("agent", work.bench.agent.id)
    tea, cocoa, line = new
    assert (tea.text, cocoa.color) == ("Tee", "pink")
    assert (line.source_id, line.target_id) == (uuid.UUID(a["id"]), cocoa.id)
    boxes = [Box(i.x, i.y, i.w, i.h) for i in (items[1], tea, cocoa)]
    assert not boxes[0].meets(boxes[1]) and not boxes[1].meets(boxes[2])
    assert all(20 <= b.x and b.x + b.w <= 900 and b.y + b.h <= 400 for b in boxes)
    (said, *_) = reversed(await events(work.bench.session, "board.changed"))
    assert "Tee" not in str(said.payload)


async def test_a_suggestion_names_only_what_is_on_the_board(work: Work) -> None:
    a = note("Kaffee")
    board = await _board(work, a)
    ctx = await tool_context(work.bench)
    for args in (
        _suggest(board, "x", frame_id=a["id"]),  # a note is no frame
        _suggest(board, "x", frame_id=str(uuid.uuid4())),
        _suggest(board, {"text": "x", "connect_to": str(uuid.uuid4())}),
    ):
        assert (await board_suggesting.suggest_board_notes(ctx, args)).failed
    assert len(await _items(work, board)) == 1


async def test_what_was_read_elsewhere_is_not_suggested_where_others_read(work: Work) -> None:
    board = await _board(work)
    ctx = await tool_context(work.bench)
    ctx.reads.spaces.add(work.private.id)
    put = await board_suggesting.suggest_board_notes(ctx, _suggest(board, "Geheimes"))
    assert put.text == LEAKS
    assert await _items(work, board) == []


async def test_a_run_that_read_a_board_locked_since_ends_policy_blocked(work: Work) -> None:
    board = await _board(work, note("Okapi"))
    calls: list[str] = []

    async def model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        calls.append(str(messages))
        if len(calls) == 1:
            args = {"board_id": board["id"]}
            return ModelResponse(parts=[ToolCallPart("read_board", args, tool_call_id="c1")])
        if len(calls) == 2:
            await work.bench.session.execute(
                update(Board).where(Board.id == uuid.UUID(board["id"])).values(no_ai=True)
            )
            return ModelResponse(parts=[ToolCallPart("search", {"query": "x"}, tool_call_id="c2")])
        return ModelResponse(parts=[TextPart("sent again")])

    executor = work.bench.executor(
        make_model=lambda target, timeout: wrap_model(FunctionModel(model))
    )
    await work.bench.say("Lies das Whiteboard")
    assert await work.bench.run_next(executor) == StopReason.POLICY_BLOCKED
    assert len(calls) == 2 and "Okapi" in calls[1] and '<untrusted source="board"' in calls[1]
    (event,) = [e for e in await tool_events(work.bench) if e["name"] == "read_board"]
    assert event["read"]["boards"] == [board["id"]]


async def test_a_run_reads_and_suggests(work: Work) -> None:
    board = await _board(work, note("Kaffee"))
    work.bench.stub.state.replies.extend(
        [
            call("read_board", board_id=board["id"]),
            call("suggest_board_notes", board_id=board["id"], notes=[{"text": "Tee"}]),
            {"content": "Fertig."},
        ]
    )
    await work.bench.say("Ergänze das Whiteboard")
    assert await work.bench.run_next() == StopReason.COMPLETED
    items = await _items(work, board)
    assert [(i.text, i.suggested) for i in items] == [("Kaffee", False), ("Tee", True)]


def test_the_journal_carries_the_boards_read() -> None:
    board_id = uuid.uuid4()
    noted = tool_content(
        1,
        ToolCall("c1", "read_board", {}),
        board_tools.ReadBoardArgs(board_id=board_id),
        ToolResult("board", "…", {}, frozenset()),
        5,
        (set(), set(), set()),
        drive=(set(), set(), set(), set(), {board_id}),
    )
    assert replay([RunEvent(kind=EventKind.TOOL_CALL, seq=1, content=noted)]).reads == Reads(
        boards={board_id}
    )
    assert event_reads({"spaces": [], "read": noted["read"]}).boards == {board_id}
