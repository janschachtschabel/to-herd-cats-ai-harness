"""What lies on a board: made, moved, connected, deleted and brought back; two people at one
note; reading only what changed since a revision."""

from typing import Any

import pytest

from app.modules.boards import items as board_items
from tests.factories_boards import (
    Everyone,
    change,
    code,
    everyone,
    frame,
    joined,
    new_board,
    note,
    read_all,
)

__all__ = ["everyone"]


@pytest.fixture
async def board(everyone: Everyone) -> str:
    return str((await new_board(everyone.editor.client, everyone.space.id))["id"])


def _by_id(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in items}


async def test_notes_frames_and_connections(everyone: Everyone, board: str) -> None:
    a, b, f = note("Erste\n\n\n\nIdee ", color="green", x=-40, y=20), note("Zweite"), frame()
    line = joined(a, b, " führt \n zu ")
    made = await change(everyone.editor.client, board, create=[line, a, b, f])
    assert made["revision"] == 4 and not made["more"]
    items = _by_id(await read_all(everyone.viewer.client, board))
    assert items[a["id"]]["text"] == "Erste\n\nIdee"
    assert (items[a["id"]]["x"], items[a["id"]]["color"]) == (-40, "green")
    assert items[line["id"]]["text"] == "führt zu"
    assert items[a["id"]]["author"] == {
        "type": "user",
        "id": str(everyone.editor.user.id),
        "name": everyone.editor.user.name,
    }
    refused = await everyone.viewer.client.post(
        f"/api/boards/{board}/changes", json={"create": [note()]}
    )
    assert refused.status_code == 403


async def test_the_same_request_twice_makes_nothing_twice(everyone: Everyone, board: str) -> None:
    a = note()
    await change(everyone.editor.client, board, create=[a])
    again = await change(everyone.editor.client, board, 409, create=[a, note()])
    assert code(again) == "board.item_exists"
    assert again["error"]["details"] == {"ids": [a["id"]]}
    assert len(await read_all(everyone.editor.client, board)) == 1


async def test_two_people_at_one_note(everyone: Everyone, board: str) -> None:
    a, b = note("A"), note("B")
    await change(everyone.editor.client, board, create=[a, b])
    await change(everyone.second.client, board, update=[{"id": a["id"], "version": 1, "x": 90}])
    late = await change(
        everyone.editor.client,
        board,
        409,
        update=[
            {"id": a["id"], "version": 1, "text": "überschreibt"},
            {"id": b["id"], "version": 1, "text": "auch nicht"},
        ],
    )
    assert code(late) == "board.item_conflict"
    assert late["error"]["details"] == {"ids": [a["id"]]}
    items = _by_id(await read_all(everyone.editor.client, board))
    assert (items[a["id"]]["text"], items[a["id"]]["x"], items[b["id"]]["text"]) == ("A", 90, "B")


async def test_a_change_that_changes_nothing_raises_nothing(everyone: Everyone, board: str) -> None:
    a = note("A")
    await change(everyone.editor.client, board, create=[a])
    same = await change(
        everyone.editor.client, board, update=[{"id": a["id"], "version": 1, "text": "A"}]
    )
    assert (same["items"], same["revision"]) == ([], 1)


async def test_deleting_a_note_takes_its_connections_along_and_back(
    everyone: Everyone, board: str
) -> None:
    a, b = note("A"), note("B")
    line = joined(a, b)
    await change(everyone.editor.client, board, create=[a, b, line])
    gone = await change(everyone.editor.client, board, delete=[{"id": a["id"], "version": 1}])
    assert {i["id"] for i in gone["items"]} == {a["id"], line["id"]}
    assert all(i["deleted"] and i["text"] == "" for i in gone["items"])
    twice = await change(everyone.second.client, board, delete=[{"id": a["id"], "version": 1}])
    assert twice["items"] == []
    edited = await change(
        everyone.second.client, board, 409, update=[{"id": a["id"], "version": 2, "x": 1}]
    )
    assert code(edited) == "board.item_conflict"
    alone = await change(everyone.editor.client, board, restore=[line["id"]])
    assert alone["items"] == []
    back = await change(everyone.editor.client, board, restore=[a["id"]])
    assert {i["id"] for i in back["items"]} == {a["id"], line["id"]}
    assert len(await read_all(everyone.editor.client, board, live=True)) == 3


async def test_a_connection_needs_two_items_of_the_board(everyone: Everyone, board: str) -> None:
    other = (await new_board(everyone.editor.client, everyone.space.id, "Anderes"))["id"]
    a, elsewhere = note(), note()
    await change(everyone.editor.client, other, create=[elsewhere])
    b = note()
    line = joined(a, b)
    await change(everyone.editor.client, board, create=[a, b, line])
    for wrong in (joined(a, elsewhere), joined(a, note()), joined(a, line)):
        answer = await change(everyone.editor.client, board, 422, create=[wrong])
        assert code(answer) == "board.connection_invalid"
    for broken in (
        joined(a, a),
        {**note(), "source_id": a["id"]},
        {**joined(a, b), "target_id": None},
    ):
        assert code(await change(everyone.editor.client, board, 422, create=[broken])) == (
            "validation_failed"
        )


async def test_bounds_of_a_change(everyone: Everyone, board: str) -> None:
    a = note()
    await change(everyone.editor.client, board, create=[a])
    ref = {"id": a["id"], "version": 1}
    for body in (
        {},
        {"create": [note("x" * 2001)]},
        {"create": [note(x=1_000_001)]},
        {"create": [note(w=19)]},
        {"create": [frame("x" * 201)]},
        {"create": [note(color="red")]},
        {"create": [note(suggested=True)]},
        {"update": [{**ref, "suggested": True}]},
        {"update": [ref], "delete": [ref]},
        {"create": [note() for _ in range(201)]},
    ):
        assert code(await change(everyone.editor.client, board, 422, **body)) == "validation_failed"
    f = frame()
    await change(everyone.editor.client, board, create=[f])
    long = {"id": f["id"], "version": 1, "text": "x" * 201}
    assert code(await change(everyone.editor.client, board, 422, update=[long])) == (
        "validation_failed"
    )


async def test_reading_only_what_changed(everyone: Everyone, board: str) -> None:
    notes = [note(str(n)) for n in range(5)]
    made = await change(everyone.editor.client, board, create=notes)
    assert [i["text"] for i in await read_all(everyone.viewer.client, board, limit=2)] == list(
        "01234"
    )
    await change(
        everyone.editor.client,
        board,
        update=[{"id": notes[1]["id"], "version": 1, "text": "neu"}],
        delete=[{"id": notes[3]["id"], "version": 1}],
    )
    delta = await read_all(everyone.viewer.client, board, since=made["revision"])
    assert [(i["id"], i["deleted"]) for i in delta] == [
        (notes[1]["id"], False),
        (notes[3]["id"], True),
    ]
    live = await read_all(everyone.viewer.client, board, live=True)
    assert {i["id"] for i in live} == {n["id"] for n in notes} - {notes[3]["id"]}


async def test_a_board_is_full_at_some_point(
    everyone: Everyone, board: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(board_items, "MAX_ELEMENTS", 2)
    monkeypatch.setattr(board_items, "MAX_CONNECTIONS", 1)
    a, b = note(), note()
    await change(everyone.editor.client, board, create=[a, b, joined(a, b)])
    for more in (note(), joined(b, a)):
        assert code(await change(everyone.editor.client, board, 409, create=[more])) == "board.full"
    assert len(await read_all(everyone.editor.client, board)) == 3
    await change(everyone.editor.client, board, delete=[{"id": a["id"], "version": 1}])
    await change(everyone.editor.client, board, create=[note()])
    assert code(await change(everyone.editor.client, board, 409, restore=[a["id"]])) == "board.full"


async def test_a_connection_is_led_to_another_item(everyone: Everyone, board: str) -> None:
    a, b, f = note("A"), note("B"), frame()
    line = joined(a, b)
    await change(everyone.editor.client, board, create=[a, b, f, line])
    led = {"id": line["id"], "version": 1, "target_id": f["id"]}
    await change(everyone.editor.client, board, update=[led])
    now = _by_id(await read_all(everyone.viewer.client, board))[line["id"]]
    assert (now["source_id"], now["target_id"], now["version"]) == (a["id"], f["id"], 2)
    # Turned round in one change; with what it lies at now it goes.
    turned = {"id": line["id"], "version": 2, "source_id": f["id"], "target_id": a["id"]}
    await change(everyone.editor.client, board, update=[turned])
    await change(everyone.editor.client, board, delete=[{"id": f["id"], "version": 1}])
    assert _by_id(await read_all(everyone.viewer.client, board))[line["id"]]["deleted"]


async def test_a_connection_is_never_led_astray(everyone: Everyone, board: str) -> None:
    a, b, gone = note("A"), note("B"), note("weg")
    line, other = joined(a, b), joined(b, a)
    await change(everyone.editor.client, board, create=[a, b, gone, line, other])
    await change(everyone.editor.client, board, delete=[{"id": gone["id"], "version": 1}])
    elsewhere = str((await new_board(everyone.editor.client, everyone.space.id))["id"])
    foreign = note("anderswo")
    await change(everyone.editor.client, elsewhere, create=[foreign])
    for end in (a, gone, foreign, other, note("nie gemacht")):
        led = {"id": line["id"], "version": 1, "target_id": end["id"]}
        refused = await change(everyone.editor.client, board, 422, update=[led])
        assert code(refused) == "board.connection_invalid"
    on_a_note = {"id": a["id"], "version": 1, "source_id": b["id"]}
    refused = await change(everyone.editor.client, board, 422, update=[on_a_note])
    assert code(refused) == "board.connection_invalid"


async def test_frames_have_a_place_in_the_order(everyone: Everyone, board: str) -> None:
    first, second, a = frame("Eins"), frame("Zwei", slide=1), note("A")
    await change(everyone.editor.client, board, create=[first, second, a])
    items = _by_id(await read_all(everyone.viewer.client, board))
    assert [items[i["id"]]["slide"] for i in (first, second, a)] == [0, 1, 0]
    placed = [{"id": first["id"], "version": 1, "slide": 1}]
    placed.append({"id": second["id"], "version": 1, "slide": 2})
    await change(everyone.editor.client, board, update=placed)
    await change(
        everyone.editor.client, board, update=[{"id": first["id"], "version": 2, "slide": 0}]
    )
    items = _by_id(await read_all(everyone.viewer.client, board))
    assert [items[i["id"]]["slide"] for i in (first, second)] == [0, 2]
    await change(everyone.editor.client, board, 422, create=[note(slide=3)])
    await change(
        everyone.editor.client, board, 422, update=[{"id": a["id"], "version": 1, "slide": 3}]
    )
