"""The catalog's tools for whiteboards (`catalog.py`): reading them and suggesting notes,
each with its level and effect, in the order a run offers them."""

from app.core.permissions import Action
from app.modules.agents.toolbox import board_suggesting, board_tools
from app.modules.agents.toolbox.base import Effect, ToolSpec

READ = Effect.READ
WRITE = Effect.WRITE

BOARDS: tuple[ToolSpec, ...] = (
    ToolSpec(
        "list_boards",
        "The whiteboards you may read, newest first, of one space (space_id) or of all: id, "
        "space, title, number of notes. Pass the last id as after for more.",
        board_tools.ListBoardsArgs,
        board_tools.list_boards,
        1,
        READ,
    ),
    ToolSpec(
        "read_board",
        "Read one whiteboard by its id (from list_boards), in parts: its notes, "
        "texts, stickers and pictures (only what people wrote about a picture) with their ids "
        "and how many people voted what on them, by frame, then what is connected with what. A note marked as a "
        "suggestion came from an AI member and nobody has taken it over yet. An indented "
        "line belongs to the note above it.",
        board_tools.ReadBoardArgs,
        board_tools.read_board,
        1,
        READ,
    ),
    ToolSpec(
        "suggest_board_notes",
        "Put 1 to 20 short notes on a whiteboard (by its id) as suggestions that people "
        "take over or dismiss: in a frame (frame_id), each note joined to something there "
        "(connect_to), or beside what is there. What is on the board is never changed.",
        board_suggesting.SuggestNotesArgs,
        board_suggesting.suggest_board_notes,
        2,
        WRITE,
        board_suggesting.suggest_subjects,
        Action.BOARD_EDIT,
    ),
)
