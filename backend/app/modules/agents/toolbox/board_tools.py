"""`list_boards` and `read_board`: whiteboards for an AI member, also over `/mcp`. Only what
the caller may read and AI may see (`boards/ai_reading.py`); anything else answers like an
unknown id. A board read is noted in `Reads.boards`, so that one locked for AI or deleted
since stops the run; a list notes its spaces."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import NotFound
from app.modules.agents.toolbox.base import NOT_FOUND, CallContext
from app.modules.agents.toolbox.shown import shown, within
from app.modules.agents.toolbox.skill_tools import most_parts, split
from app.modules.boards.ai_reading import BoardReader
from app.modules.boards.arrange import as_text
from app.modules.boards.models import Board
from app.runtime.loop import ToolResult

SOURCE = "board"
BOARDS = 50
MAX_CHARS = 200_000


class ListBoardsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID | None = None
    after: uuid.UUID | None = None


class ReadBoardArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    board_id: uuid.UUID
    part: Annotated[int, Field(ge=1, le=most_parts(MAX_CHARS))] = 1


async def list_boards(ctx: CallContext, args: ListBoardsArgs) -> ToolResult:
    found = await BoardReader(ctx.session, ctx.actor).listed(
        ctx.location, space_id=args.space_id, after=args.after, limit=BOARDS + 1
    )
    lines: list[str] = []
    spaces: set[uuid.UUID] = set()
    last: uuid.UUID | None = None
    for one in found[:BOARDS]:
        board = one.board
        line = (
            f"- board id={board.id} space={shown(one.space_name)} "
            f"title={shown(board.title)} notes={one.elements}"
        )
        if not within(lines, line):
            break
        lines.append(line)
        spaces.add(board.space_id)
        last = board.id
    ctx.reads.spaces |= spaces
    if len(lines) < len(found):
        lines.append(f"(more: call again with after={last})")
    return ToolResult(SOURCE, "\n".join(lines) or NOT_FOUND, {}, frozenset(spaces))


async def reached(ctx: CallContext, board_id: uuid.UUID) -> Board | None:
    try:
        return await BoardReader(ctx.session, ctx.actor).board(board_id)
    except NotFound:
        return None


async def read_board(ctx: CallContext, args: ReadBoardArgs) -> ToolResult:
    attrs = {"id": str(args.board_id)}
    board = await reached(ctx, args.board_id)
    if board is None:
        return ToolResult(SOURCE, NOT_FOUND, attrs)
    ctx.reads.spaces.add(board.space_id)
    ctx.reads.boards.add(board.id)
    spaces = frozenset({board.space_id})
    reader = BoardReader(ctx.session, ctx.actor)
    items = await reader.items(board)
    whole = as_text(items, await reader.votes(items))
    parts = split(whole[:MAX_CHARS])
    if args.part > len(parts):
        return ToolResult(SOURCE, f"The board has {len(parts)} parts.", attrs, spaces)
    head = f"Whiteboard {shown(board.title)}, part {args.part} of {len(parts)}"
    if args.part < len(parts):
        head += f": call read_board with part={args.part + 1} for the rest"
    if len(whole) > MAX_CHARS:
        head += "; the board holds more than what can be read here"
    return ToolResult(SOURCE, f"{head}\n\n{parts[args.part - 1]}", attrs, spaces)
