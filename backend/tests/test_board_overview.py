"""All whiteboards of one's own spaces in one list (`GET /api/boards`), the one changed last
first."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.models import Board
from tests.factories_boards import SETTINGS, Everyone, change, everyone, new_board, note
from tests.factories_spaces import MakeSpace

__all__ = ["everyone"]

NOON = datetime(2027, 1, 1, 12, tzinfo=UTC)


async def _dated(session: AsyncSession, board_id: str, minutes: int) -> None:
    stmt = update(Board).where(Board.id == board_id)
    await session.execute(stmt.values(updated_at=NOON + timedelta(minutes=minutes)))


async def test_boards_of_all_ones_spaces_the_last_changed_first(
    everyone: Everyone, session: AsyncSession, make_space: MakeSpace
) -> None:
    viewer, editor = everyone.viewer.client, everyone.editor.client
    open_space = await make_space("open", members=[(everyone.editor.user, "editor")])
    hidden = await make_space("team", members=[(everyone.editor.user, "editor")])
    first = await new_board(editor, everyone.space.id, "Erstes")
    second = await new_board(editor, open_space.id, "Zweites")
    secret = await new_board(editor, hidden.id, "Geheimes")
    await change(editor, first["id"], create=[note()])
    for at, board in enumerate((second, secret, first)):
        await _dated(session, board["id"], at)

    page = (await viewer.get("/api/boards")).json()
    assert [b["id"] for b in page["items"]] == [first["id"], second["id"]]
    assert [b["space_name"] for b in page["items"]] == [everyone.space.name, open_space.name]
    assert [b["elements"] for b in page["items"]] == [1, 0]
    assert page["next_cursor"] is None

    one = (await viewer.get("/api/boards", params={"limit": 1})).json()
    rest = await viewer.get("/api/boards", params={"limit": 1, "cursor": one["next_cursor"]})
    assert [b["id"] for b in rest.json()["items"]] == [second["id"]]
    assert (await viewer.get("/api/boards", params={"cursor": "nonsense"})).status_code == 422


async def test_admin_power_and_deleted_boards_add_nothing(everyone: Everyone) -> None:
    editor = everyone.editor.client
    board = await new_board(editor, everyone.space.id)
    assert (await everyone.admin.client.get("/api/boards")).json()["items"] == []
    await editor.delete(f"/api/boards/{board['id']}", params={"version": 1})
    assert (await editor.get("/api/boards")).json()["items"] == []


@pytest.mark.parametrize("path", ["/api/boards"])
async def test_switched_off_there_is_no_list(everyone: Everyone, path: str) -> None:
    await everyone.admin.client.put(SETTINGS, json={"enabled": False, "version": 1})
    r = await everyone.editor.client.get(path)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "board.not_found")
