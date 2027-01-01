"""Votes and reactions on what lies on a board: whoever reads may vote, everyone sees the
counts and their own, and nobody's edit is in the way of a vote."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.factories_boards import (
    Everyone,
    change,
    code,
    everyone,
    joined,
    new_board,
    note,
    read_all,
)

__all__ = ["everyone"]


@pytest.fixture
async def board(everyone: Everyone) -> str:
    return str((await new_board(everyone.editor.client, everyone.space.id))["id"])


async def _vote(
    client: AsyncClient, board: str, item: str, symbol: str, *, off: bool = False, expect: int = 200
) -> dict[str, Any]:
    path = f"/api/boards/{board}/items/{item}/votes/{symbol}"
    r = await client.request("DELETE" if off else "PUT", path)
    assert r.status_code == expect, r.text
    answer: dict[str, Any] = r.json()
    return answer


def _votes(item: dict[str, Any]) -> dict[str, tuple[int, bool]]:
    return {v["symbol"]: (v["count"], v["mine"]) for v in item["votes"]}


async def test_readers_vote_and_everyone_sees_the_counts(everyone: Everyone, board: str) -> None:
    a = note()
    made = await change(everyone.editor.client, board, create=[a])
    assert made["items"][0]["votes"] == []
    await _vote(everyone.viewer.client, board, a["id"], "up")
    answer = await _vote(everyone.editor.client, board, a["id"], "up")
    assert _votes(answer["items"][0]) == {"up": (2, True)}
    await _vote(everyone.viewer.client, board, a["id"], "star")
    seen = await read_all(everyone.editor.client, board, since=made["revision"])
    assert [_votes(i) for i in seen] == [{"up": (2, True), "star": (1, False)}]
    assert seen[0]["version"] == 1  # a vote is no change of the note's words or place
    await change(everyone.editor.client, board, update=[{"id": a["id"], "version": 1, "x": 9}])


async def test_up_and_down_exclude_each_other(everyone: Everyone, board: str) -> None:
    a, viewer = note(), everyone.viewer.client
    await change(everyone.editor.client, board, create=[a])
    for symbol in ("up", "heart", "down"):
        answer = await _vote(viewer, board, a["id"], symbol)
    assert _votes(answer["items"][0]) == {"down": (1, True), "heart": (1, True)}
    answer = await _vote(viewer, board, a["id"], "down", off=True)
    assert _votes(answer["items"][0]) == {"heart": (1, True)}


async def test_the_same_vote_twice_changes_nothing(everyone: Everyone, board: str) -> None:
    a, viewer = note(), everyone.viewer.client
    await change(everyone.editor.client, board, create=[a])
    once = await _vote(viewer, board, a["id"], "up")
    again = await _vote(viewer, board, a["id"], "up")
    assert once["items"] == again["items"] and once["revision"] == again["revision"]
    await _vote(viewer, board, a["id"], "star", off=True)
    assert (await viewer.get(f"/api/boards/{board}")).json()["revision"] == once["revision"]


async def test_what_cannot_be_voted_on(everyone: Everyone, board: str) -> None:
    a, b = note(), note()
    line = joined(a, b)
    await change(everyone.editor.client, board, create=[a, b, line])
    await change(everyone.editor.client, board, delete=[{"id": b["id"], "version": 1}])
    other = str((await new_board(everyone.editor.client, everyone.space.id))["id"])
    viewer = everyone.viewer.client
    for where, item in ((board, line["id"]), (board, b["id"]), (other, a["id"])):
        assert code(await _vote(viewer, where, item, "up", expect=404)) == "board.item_not_found"
    await _vote(viewer, board, a["id"], "banana", expect=422)
    outside = await _vote(everyone.outsider.client, board, a["id"], "up", expect=404)
    assert code(outside) == "board.not_found"


async def test_clearing_the_votes_for_a_new_round(everyone: Everyone, board: str) -> None:
    a, b, c = note(), note(), note()
    await change(everyone.editor.client, board, create=[a, b, c])
    for item in (a, b):
        await _vote(everyone.viewer.client, board, item["id"], "up")
    assert (await everyone.viewer.client.delete(f"/api/boards/{board}/votes")).status_code == 403
    r = await everyone.editor.client.delete(f"/api/boards/{board}/votes")
    assert r.status_code == 200, r.text
    assert {i["id"] for i in r.json()["items"]} == {a["id"], b["id"]}
    assert all(i["votes"] == [] for i in await read_all(everyone.viewer.client, board))


async def test_votes_come_back_with_a_deleted_note(everyone: Everyone, board: str) -> None:
    a, editor = note(), everyone.editor.client
    await change(editor, board, create=[a])
    await _vote(editor, board, a["id"], "up")
    gone = await change(editor, board, delete=[{"id": a["id"], "version": 1}])
    assert gone["items"][0]["votes"] == []
    back = await change(editor, board, restore=[a["id"]])
    assert _votes(back["items"][0]) == {"up": (1, True)}


async def test_a_vote_is_no_change_of_the_board(everyone: Everyone, board: str) -> None:
    editor = everyone.editor.client
    item = (await change(editor, board, create=[note()]))["items"][0]
    before = (await editor.get(f"/api/boards/{board}")).json()["updated_at"]
    voted = (await _vote(everyone.viewer.client, board, item["id"], "up"))["items"][0]
    assert voted["updated_at"] == item["updated_at"]
    assert (await editor.get(f"/api/boards/{board}")).json()["updated_at"] == before
