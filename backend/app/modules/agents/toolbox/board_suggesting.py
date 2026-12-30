"""`suggest_board_notes`: notes an AI member puts on a whiteboard as suggestions, which people
take over or dismiss. It writes, though only suggestions: whoever reads the board sees them
at once, so the rules of every writing tool hold (`writing.py`). What is on the board is
never changed."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.access import Action, can
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext
from app.modules.agents.toolbox.board_tools import SOURCE, reached
from app.modules.agents.toolbox.writing import by, effect, key_for, leaks_into, refusal
from app.modules.boards.ai_reading import BoardReader
from app.modules.boards.arrange import place
from app.modules.boards.item_models import ItemColor, ItemKind
from app.modules.boards.item_schemas import BoardChanges, ItemNew
from app.modules.boards.items import BoardItemService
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
    items = await BoardReader(ctx.session, ctx.actor).items(board)
    there = {i.id: i for i in items if i.kind != ItemKind.CONNECTION}
    frame = there.get(args.frame_id) if args.frame_id else None
    if args.frame_id and (frame is None or frame.kind != ItemKind.FRAME):
        return refusal(SOURCE, "There is no such frame on the board.", attrs)
    ends = [note.connect_to for note in args.notes if note.connect_to]
    if any(end not in there for end in ends):
        return refusal(SOURCE, "connect_to names nothing on the board.", attrs)
    boxes = place(items, len(args.notes), frame=frame, near=there[ends[0]] if ends else None)

    def new(n: int, note: SuggestedNote) -> list[ItemNew]:
        key = key_for(ctx, "suggest_board_notes", board.id, n, note.model_dump_json())
        box = boxes[n]
        made = ItemNew(
            id=key, kind=ItemKind.NOTE, text=note.text, color=note.color,
            x=box.x, y=box.y, w=box.w, h=box.h,
        )  # fmt: skip
        if note.connect_to is None:
            return [made]
        line = ItemNew(
            id=uuid.uuid5(key, "connection"),
            kind=ItemKind.CONNECTION,
            source_id=note.connect_to,
            target_id=key,
        )
        return [made, line]

    async def write() -> ToolResult:
        create = [item for n, note in enumerate(args.notes) for item in new(n, note)]
        await BoardItemService(ctx.session).change(
            ctx.actor, board.id, BoardChanges(create=create), by=by(ctx), suggested=True
        )
        return ToolResult(
            SOURCE,
            f"Suggested {len(args.notes)} notes. People on the board take them over or not.",
            attrs,
            frozenset({board.space_id}),
        )

    return await effect(ctx, SOURCE, attrs, write)
