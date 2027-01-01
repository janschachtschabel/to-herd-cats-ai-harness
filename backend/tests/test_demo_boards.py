"""The demo's whiteboard (app/demo/boards.py): both people's ideas, grouped and joined, in
the language of the demo. The demo itself comes from the fixture of test_demo_seed."""

from typing import Any

from tests.test_demo_seed import _get, demo  # noqa: F401 -- the fixture


async def test_a_whiteboard_with_the_ideas_of_two_people(
    demo: dict[str, Any],  # noqa: F811
) -> None:
    seeded, clara = demo["seeded"], demo["clients"]["clara"]
    page = await _get(clara, f"/api/spaces/{seeded.space_id}/boards")
    [board] = page["items"]
    assert (board["id"], board["title"]) == (seeded.board_id, "Ideen für den Kick-off")
    items = (await _get(clara, f"/api/boards/{board['id']}/items"))["items"]
    kinds = sorted(item["kind"] for item in items)
    assert kinds == ["connection", "frame", "frame", *["note"] * 5, "sticker", "text"]
    assert {item["author"]["name"] for item in items} == {"Anna Nord", "Ben Berg"}
    votes = {item["text"][:8]: item["votes"] for item in items if item["votes"]}
    assert votes["Offene F"] == [{"symbol": "up", "count": 3, "mine": True}]
    assert sum(vote["count"] for counted in votes.values() for vote in counted) == 6
