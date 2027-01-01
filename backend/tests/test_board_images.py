"""Pictures on a board: a JPEG without metadata, seen by whoever reads the board."""

from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient, Response
from uuid_utils.compat import uuid7

from app.modules.boards import images as board_images
from app.modules.boards import items as board_items
from tests.factories_boards import (
    SETTINGS,
    Everyone,
    change,
    code,
    everyone,
    new_board,
    read_all,
)

__all__ = ["everyone"]

PORTRAIT = (Path(__file__).parent / "data/people/portrait.jpg").read_bytes()


@pytest.fixture
async def board(everyone: Everyone) -> str:
    return str((await new_board(everyone.editor.client, everyone.space.id))["id"])


async def _put(client: AsyncClient, board: str, data: bytes = PORTRAIT, **fields: Any) -> Response:
    params = {"id": str(uuid7()), "x": 10, "y": -20, "w": 300, "h": 200} | fields
    headers = {"Content-Type": "image/jpeg"}
    return await client.post(
        f"/api/boards/{board}/images", params=params, content=data, headers=headers
    )


async def test_a_picture_lies_on_the_board_and_readers_see_it(
    everyone: Everyone, board: str
) -> None:
    r = await _put(everyone.editor.client, board)
    assert r.status_code == 200, r.text
    item = r.json()["items"][0]
    assert (item["kind"], item["text"], item["x"], item["w"]) == ("image", "", 10, 300)
    words = {"id": item["id"], "version": 1, "text": " Unser \n Regal "}
    said = await change(everyone.editor.client, board, update=[words])
    assert said["items"][0]["text"] == "Unser Regal"
    path = f"/api/boards/{board}/images/{item['id']}"
    shown = await everyone.viewer.client.get(path)
    assert shown.status_code == 200 and shown.headers["content-type"] == "image/jpeg"
    assert b"SecretCameraMaker" in PORTRAIT and b"Secret" not in shown.content
    assert shown.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in shown.headers["content-security-policy"]
    assert shown.headers["cache-control"] == "private, no-cache"
    # Kept by the browser, and asked for again each time: whoever may not see it now does not.
    known = {"If-None-Match": shown.headers["etag"]}
    again = await everyone.viewer.client.get(path, headers=known)
    assert (again.status_code, again.content) == (304, b"")
    assert (await everyone.outsider.client.get(path)).status_code == 404
    assert (await everyone.outsider.client.get(path, headers=known)).status_code == 404
    gone = [{"id": item["id"], "version": 2}]
    await change(everyone.editor.client, board, delete=gone)
    assert (await everyone.viewer.client.get(path, headers=known)).status_code == 404


async def test_who_may_not_edit_and_what_is_no_picture(everyone: Everyone, board: str) -> None:
    assert (await _put(everyone.viewer.client, board)).status_code == 403
    assert (await _put(everyone.outsider.client, board)).status_code == 404
    editor = everyone.editor.client
    assert code((await _put(editor, board, b"<svg/>")).json()) == "board.image_type"
    assert (await _put(editor, board, b"\xff" * (1024 * 1024 + 1))).status_code == 413
    wide = PORTRAIT
    at = wide.index(b"\xff\xc0")
    wide = wide[: at + 5] + (2001).to_bytes(2) + wide[at + 7 :]
    assert code((await _put(editor, board, wide)).json()) == "board.image_too_large"
    assert (await _put(editor, board, text="Worte")).status_code == 422  # never in an address
    assert await read_all(editor, board) == []
    made = {"id": str(uuid7()), "kind": "image", "text": ""}
    await change(editor, board, 422, create=[made])  # never without its picture


async def test_deleted_it_is_gone_and_comes_back_whole(everyone: Everyone, board: str) -> None:
    editor = everyone.editor.client
    item = (await _put(editor, board)).json()["items"][0]
    path = f"/api/boards/{board}/images/{item['id']}"
    await change(editor, board, delete=[{"id": item["id"], "version": 1}])
    assert code((await editor.get(path)).json()) == "board.item_not_found"
    await change(editor, board, restore=[item["id"]])
    assert (await editor.get(path)).status_code == 200
    await everyone.admin.client.put(SETTINGS, json={"enabled": False, "version": 1})
    assert (await editor.get(path)).status_code == 404


async def test_the_same_upload_twice_makes_one(everyone: Everyone, board: str) -> None:
    id_ = str(uuid7())
    assert (await _put(everyone.editor.client, board, id=id_)).status_code == 200
    again = await _put(everyone.editor.client, board, id=id_)
    assert (again.status_code, code(again.json())) == (409, "board.item_exists")


async def test_a_board_holds_a_limited_number_of_pictures(
    everyone: Everyone, board: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(board_items, "MAX_IMAGES", 1)
    editor = everyone.editor.client
    first = (await _put(editor, board)).json()["items"][0]
    full = await _put(editor, board)
    assert (full.status_code, code(full.json())) == (409, "board.images_full")
    await change(editor, board, delete=[{"id": first["id"], "version": 1}])
    assert (await _put(editor, board)).status_code == 200
    back = await change(editor, board, 409, restore=[first["id"]])
    assert code(back) == "board.images_full"


async def test_deleted_pictures_still_take_their_place(
    everyone: Everyone, board: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(board_images, "MAX_KEPT", 2)
    editor = everyone.editor.client
    for _ in range(2):
        item = (await _put(editor, board)).json()["items"][0]
        await change(editor, board, delete=[{"id": item["id"], "version": 1}])
    full = await _put(editor, board)
    assert (full.status_code, code(full.json())) == (409, "board.images_kept")
