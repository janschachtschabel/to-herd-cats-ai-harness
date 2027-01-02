"""Whiteboards for AI members: a board in words, and room for new notes."""

import uuid
from dataclasses import dataclass, field

from app.modules.boards.arrange import Box, as_text, place
from app.modules.boards.item_models import PLACE_MAX


@dataclass
class Thing:
    kind: str = "note"
    text: str = ""
    x: int = 0
    y: int = 0
    w: int = 200
    h: int = 200
    source_id: uuid.UUID | None = None
    target_id: uuid.UUID | None = None
    suggested: bool = False
    slide: int = 0
    id: uuid.UUID = field(default_factory=uuid.uuid4)


def _order(text: str, *words: str) -> None:
    places = [text.index(word) for word in words]
    assert places == sorted(places), text


def test_frames_come_first_with_what_lies_in_them() -> None:
    right = Thing("frame", "Rechts", 1000, 10, 500, 500)
    left = Thing("frame", "Links", 0, 30, 500, 500)
    items = [
        Thing(text="lose", x=0, y=2000),
        Thing(text="r1", x=1010, y=40),
        Thing(text="l3", x=10, y=260),
        Thing(text="l2", x=250, y=50),
        Thing(text="l1", x=10, y=60),  # a little lower, still the first of the row
        right,
        left,
    ]
    text = as_text(items)
    _order(text, "'Links'", ": l1", ": l2", ": l3", "'Rechts'", ": r1", "## In no frame", ": lose")
    assert f"- note id={items[0].id}: lose" in text


def test_frames_follow_the_order_they_are_played_in() -> None:
    frames = [Thing("frame", f"F{n}", n * 700, slide=slide) for n, slide in enumerate((0, 0, 2, 1))]
    _order(as_text(frames), "'F3'", "'F2'", "'F0'", "'F1'")


def test_a_note_is_in_the_smallest_frame_around_its_middle() -> None:
    outer = Thing("frame", "Außen", 0, 0, 2000, 2000)
    inner = Thing("frame", "Innen", 1000, 1000, 500, 500)
    text = as_text([outer, inner, Thing(text="drin", x=1100, y=1100)])
    _order(text, "'Außen'", "(empty)", "'Innen'", ": drin")


def test_connections_are_named_in_words() -> None:
    a, b = Thing(text="Ursache\nmit Zeile"), Thing(text="", x=300)
    gone = uuid.uuid4()
    text = as_text(
        [
            a,
            b,
            Thing("connection", "führt zu", source_id=a.id, target_id=b.id),
            Thing("connection", source_id=a.id, target_id=gone),
        ]
    )
    assert f"- 'Ursache mit Zeile' (id={a.id}) → (empty note id={b.id}): 'führt zu'" in text
    assert text.count("→") == 1
    assert "Ursache\n  mit Zeile" in text  # a line of a note never begins another one


def test_a_suggestion_is_named_as_one() -> None:
    assert "(suggestion): neu" in as_text([Thing(text="neu", suggested=True)])
    assert as_text([]) == "(the board is empty)"


def _clear(boxes: list[Box], items: list[Thing]) -> None:
    there = [Box(i.x, i.y, i.w, i.h) for i in items]
    for n, box in enumerate(boxes):
        assert not any(box.meets(other) for other in [*there, *boxes[:n]]), box


def test_new_notes_fill_the_frame_then_go_beside_everything() -> None:
    frame = Thing("frame", "F", 0, 0, 500, 300)
    lying = Thing(text="da", x=20, y=40)
    boxes = place([frame, lying], 3, frame=frame)
    assert len(boxes) == 3
    assert boxes[0] == Box(240, 40)
    assert all(b.x >= 500 for b in boxes[1:])
    _clear(boxes[1:], [frame, lying])
    _clear(boxes[:1], [lying])


def test_new_notes_lie_beside_what_they_join_and_cover_nothing() -> None:
    near = Thing(text="Idee")
    crowd = [near, *[Thing(x=260 + 220 * n, y=0) for n in range(4)], Thing("frame", x=0, y=230)]
    boxes = place(crowd, 20, near=near)
    assert len(boxes) == 20
    _clear(boxes, crowd)


def test_an_empty_board_and_one_filled_to_its_edge() -> None:
    assert place([], 1) == [Box(0, 0)]
    edge = Thing(x=PLACE_MAX - 200, y=0)
    boxes = place([edge], 20)
    _clear(boxes, [edge])
    assert all(abs(b.x) <= PLACE_MAX and abs(b.y) <= PLACE_MAX for b in boxes)
    corner = Thing("frame", x=PLACE_MAX - 20, y=PLACE_MAX - 20)
    assert len(place([corner], 20)) == 20  # beyond every edge: at it, never refused


def test_votes_stickers_and_pictures_in_words() -> None:
    voted, frame = Thing(text="(votes: up 99) Obstkorb"), Thing("frame", "Ideen", y=900, h=400)
    picture, sticker = Thing("image", "Regal", x=300), Thing("sticker", "👍", x=600)
    bare = Thing("image", x=900)
    votes = {voted.id: {"up": 3, "star": 1}, frame.id: {"heart": 2}}
    text = as_text([voted, frame, picture, sticker, bare], votes)
    assert f"- note id={voted.id} (votes: up 3, star 1): (votes: up 99) Obstkorb" in text
    assert f"'Ideen' (id={frame.id}) (votes: heart 2)" in text
    assert f"- image id={picture.id}: Regal" in text
    assert f"- image id={bare.id}: (no description)" in text
    assert f"- sticker id={sticker.id}: 👍" in text


def test_new_notes_cover_no_picture() -> None:
    picture = Thing("image", x=0, y=0, w=400, h=400)
    _clear(place([picture], 3), [picture])
