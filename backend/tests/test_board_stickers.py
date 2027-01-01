"""Stickers: one sign of a fixed list, the same in the browser."""

import json
from pathlib import Path

from uuid_utils.compat import uuid7

from app.modules.boards.item_models import STICKERS
from app.modules.boards.vote_models import VoteSymbol
from tests.factories_boards import Everyone, change, everyone, new_board

__all__ = ["everyone"]

SIGNS = Path(__file__).parents[2] / "frontend/src/features/boards/canvas/signs.json"


def test_the_browser_offers_what_the_server_takes() -> None:
    signs = json.loads(SIGNS.read_text())
    assert signs["stickers"] == list(STICKERS)
    assert list(signs["votes"]) == [v.value for v in VoteSymbol]


async def test_a_sticker_is_one_of_the_list(everyone: Everyone) -> None:
    editor = everyone.editor.client
    board = (await new_board(editor, everyone.space.id))["id"]
    sticker = {"id": str(uuid7()), "kind": "sticker", "text": "👍", "w": 80, "h": 80}
    made = await change(editor, board, create=[sticker])
    assert (made["items"][0]["kind"], made["items"][0]["text"]) == ("sticker", "👍")
    for text in ("", "Wort", "👍👍"):
        await change(editor, board, 422, create=[sticker | {"id": str(uuid7()), "text": text}])
    wrong = {"id": sticker["id"], "version": 1, "text": "Wort"}
    await change(editor, board, 422, update=[wrong])
