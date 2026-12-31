"""`suggest_board_notes`: notes an AI member puts on a whiteboard as suggestions, which people
take over or dismiss. It writes, though only suggestions: whoever reads the board sees them
at once, so the rules of every writing tool hold (`writing.py`). What is on the board is
never changed."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.access import Action, can
from app.core.errors import Conflict
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext
from app.modules.agents.toolbox.board_tools import SOURCE, reached
from app.modules.agents.toolbox.writing import by, effect, key_for, leaks_into, refusal
from app.modules.boards.ai_reading import BoardReader
from app.modules.boards.arrange import Box, holds, place
from app.modules.boards.item_models import ItemColor, ItemKind
from app.modules.boards.item_schemas import BoardChanges, ItemNew
from app.modules.boards.items import BoardItemService
from app.modules.boards.models import Board
from app.modules.boards.service import BoardService
from app.runtime.loop import ToolResult

MAX_NOTES = 20
NOTE_CHARS = 1_000

Words = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_CHARS)
]


class SuggestedNote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Words
    color: ItemColor = ItemColor.YELLOW
    connect_to: uuid.UUID | None = None  # an item of the board


class SuggestNotesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    board_id: uuid.UUID
    notes: Annotated[list[SuggestedNote], Field(min_length=1, max_length=MAX_NOTES)]
    frame_id: uuid.UUID | None = None


async def suggest_subjects(ctx: ToolContext, args: SuggestNotesArgs) -> list[Subject] | None:
    board = await reached(ctx, args.board_id)
    if board is None or not await can(ctx.session, ctx.actor, Action.BOARD_EDIT, board.space_id):
        return None
    return [Subject("board", board.id, 0, board.space_id)]


async def suggest_board_notes(ctx: ToolContext, args: SuggestNotesArgs) -> ToolResult:
    attrs = {"id": str(args.board_id)}
    board = await reached(ctx, args.board_id)
    if board is None:
        return refusal(SOURCE, NOT_FOUND, attrs)
    if why := await leaks_into(ctx, board.space_id):
        return refusal(SOURCE, why, attrs)
    laid = await _laid(ctx, board, args)
    if isinstance(laid, str):  # said before anybody is asked for a release
        return refusal(SOURCE, laid, attrs)

    async def write() -> ToolResult:
        """What the board is now, under its lock: whether AI may write there, what lies
        where."""
        await BoardService(ctx.session).reach(ctx.actor, board.id, Action.BOARD_EDIT, lock=True)
        if await reached(ctx, board.id) is None:
            return refusal(SOURCE, NOT_FOUND, attrs)
        laid = await _laid(ctx, board, args)
        if isinstance(laid, str):
            return refusal(SOURCE, laid, attrs)
        try:
            await BoardItemService(ctx.session).change(
                ctx.actor, board.id, BoardChanges(create=laid.items), by=by(ctx), suggested=True
            )
        except Conflict as exc:
            if exc.code != "board.full":
                raise
            return refusal(SOURCE, "The board is full: no more notes fit on it.", attrs)
        said = f"Suggested {len(args.notes)} notes. People on the board take them over or not."
        if laid.outside:
            said += f" {laid.outside} of them lie outside the frame, which has no more room."
        return ToolResult(SOURCE, said, attrs)

    return await effect(ctx, SOURCE, attrs, write)


@dataclass(frozen=True, slots=True)
class _Laid:
    items: list[ItemNew]
    outside: int  # notes the frame named had no room for


async def _laid(ctx: ToolContext, board: Board, args: SuggestNotesArgs) -> _Laid | str:
    """The notes at free places, or why not."""
    lying = await BoardReader(ctx.session, ctx.actor).items(board)
    there = {i.id: i for i in lying if i.kind != ItemKind.CONNECTION}
    frame = there.get(args.frame_id) if args.frame_id else None
    if args.frame_id and (frame is None or frame.kind != ItemKind.FRAME):
        return "There is no such frame on the board."
    if any(note.connect_to and note.connect_to not in there for note in args.notes):
        return "connect_to names nothing on the board."
    boxes: dict[int, Box] = {}
    for end in dict.fromkeys(note.connect_to for note in args.notes):
        those = [n for n, note in enumerate(args.notes) if note.connect_to == end]
        near = there[end] if end else None
        found = place(lying, len(those), frame=frame, near=near, besides=list(boxes.values()))
        boxes |= dict(zip(those, found, strict=True))
    items: list[ItemNew] = []
    for n, note in enumerate(args.notes):
        key, box = (
            key_for(ctx, "suggest_board_notes", board.id, n, note.model_dump_json()),
            boxes[n],
        )
        items.append(
            ItemNew(
                id=key,
                kind=ItemKind.NOTE,
                text=note.text,
                color=note.color,
                x=box.x,
                y=box.y,
                w=box.w,
                h=box.h,
            )  # fmt: skip
        )
        if note.connect_to is not None:
            line = uuid.uuid5(key, "connection")
            items.append(
                ItemNew(id=line, kind=ItemKind.CONNECTION, source_id=note.connect_to, target_id=key)
            )
    outside = 0
    if frame is not None:
        outside = sum(not holds(frame, box) for box in boxes.values())
    return _Laid(items, outside)
