"""A board in words, and room on it for new notes; pure.

A note is in the smallest frame that holds its middle. Read is frame by frame, in the order
they are played in (from top left to bottom right unless told), then what is in no frame,
then what is joined with what."""

from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.boards.item_models import PLACE_MAX, SLIDE_MAX, ItemKind

NOTE_SIZE = 200
GAP = 20
COLUMNS = 4  # of new notes in no frame
LOOKED_AT = 400  # places tried beside or below what is there
WRAPPED = 500  # characters of a note in one line
JOINS, HOLDS = ItemKind.CONNECTION, ItemKind.FRAME  # all other kinds lie in frames
NAMED = 60  # characters of a note's text where a connection names it


class Item(Protocol):
    @property
    def id(self) -> UUID: ...
    @property
    def kind(self) -> str: ...
    @property
    def text(self) -> str: ...
    @property
    def x(self) -> int: ...
    @property
    def y(self) -> int: ...
    @property
    def w(self) -> int: ...
    @property
    def h(self) -> int: ...
    @property
    def source_id(self) -> UUID | None: ...
    @property
    def target_id(self) -> UUID | None: ...
    @property
    def suggested(self) -> bool: ...
    @property
    def slide(self) -> int: ...


@dataclass(frozen=True, slots=True)
class Box:
    x: int
    y: int
    w: int = NOTE_SIZE
    h: int = NOTE_SIZE

    def meets(self, other: "Box") -> bool:
        return (
            self.x < other.x + other.w
            and other.x < self.x + self.w
            and self.y < other.y + other.h
            and other.y < self.y + self.h
        )


def _box(item: Item) -> Box:
    return Box(item.x, item.y, item.w, item.h)


def _by_place(items: Collection[Item]) -> list[Item]:
    """Rows from the top; what begins less than half a note lower is in the same row."""
    rows: list[list[Item]] = []
    for item in sorted(items, key=lambda i: (i.y, i.x, i.id)):
        if rows and item.y - rows[-1][0].y < NOTE_SIZE // 2:
            rows[-1].append(item)
        else:
            rows.append([item])
    return [item for row in rows for item in sorted(row, key=lambda i: (i.x, i.y, i.id))]


def _as_played(frames: Collection[Item]) -> list[Item]:
    """Those given a place first, by it; the others as they lie."""
    return sorted(_by_place(frames), key=lambda f: f.slide or SLIDE_MAX + 1)


def frame_of(item: Item, frames: Sequence[Item]) -> Item | None:
    middle_x, middle_y = item.x + item.w / 2, item.y + item.h / 2
    around = [f for f in frames if f.x <= middle_x <= f.x + f.w and f.y <= middle_y <= f.y + f.h]
    return min(around, key=lambda f: (f.w * f.h, f.id), default=None)


def holds(frame: Item, box: Box) -> bool:
    return (
        frame.x <= box.x
        and box.x + box.w <= frame.x + frame.w
        and frame.y <= box.y
        and box.y + box.h <= frame.y + frame.h
    )


def as_text(items: Collection[Item], votes: Mapping[UUID, Mapping[str, int]] | None = None) -> str:
    """`votes`: how many voted what on an element; said before its words, so that none of
    them can claim any."""
    marks = {i.id: _mark(i, (votes or {}).get(i.id, {})) for i in items}
    frames = _as_played([i for i in items if i.kind == ItemKind.FRAME])
    words = _by_place([i for i in items if i.kind not in (JOINS, HOLDS)])
    within: dict[UUID | None, list[str]] = {}
    for item in words:
        frame = frame_of(item, frames)
        line = _line(item, marks[item.id])
        within.setdefault(frame.id if frame else None, []).append(line)
    parts = [
        _section(f"## Frame {_name(f)} (id={f.id}){marks[f.id]}", within.get(f.id, []))
        for f in frames
    ]
    if loose := within.get(None):
        parts.append(_section("## In no frame" if frames else "## Notes", loose))
    known = {i.id: i for i in items if i.kind != ItemKind.CONNECTION}
    joined = [
        f"- {_end(known[c.source_id])} → {_end(known[c.target_id])}"
        + (f": {c.text!r}" if c.text else "")
        + (" (suggestion)" if c.suggested else "")
        for c in items
        if c.source_id in known and c.target_id in known
    ]
    if joined:
        parts.append(_section("## Connections", joined))
    return "\n\n".join(parts) or "(the board is empty)"


def _section(head: str, lines: Sequence[str]) -> str:
    return "\n".join([head, *(lines or ["(empty)"])])


def _line(item: Item, mark: str) -> str:
    """A note's own lines are indented, and short enough that a part of the text always ends
    with a line: none of its words ever stands where an item begins."""
    lines = [
        line[at : at + WRAPPED]
        for line in item.text.splitlines()
        for at in range(0, max(len(line), 1), WRAPPED)
    ]
    nothing = "(no description)" if item.kind == ItemKind.IMAGE else "(empty)"
    text = "\n  ".join(lines) or nothing
    return f"- {item.kind} id={item.id}{mark}: {text}"


def _mark(item: Item, votes: Mapping[str, int]) -> str:
    counts = ", ".join(f"{symbol} {count}" for symbol, count in votes.items())
    return (" (suggestion)" if item.suggested else "") + (f" (votes: {counts})" if counts else "")


def _end(item: Item) -> str:
    return f"{_name(item)} (id={item.id})" if item.text.strip() else _name(item)


def _name(item: Item) -> str:
    flat = " ".join(item.text.split())
    if not flat:
        return f"(empty {item.kind} id={item.id})"
    return repr(flat if len(flat) <= NAMED else flat[: NAMED - 1] + "…")


def place(
    items: Collection[Item],
    count: int,
    *,
    frame: Item | None = None,
    near: Item | None = None,
    besides: Sequence[Box] = (),
) -> list[Box]:
    """Free places for `count` notes: in the frame while it has room, else beside `near`,
    else to the right of everything. Nothing there is covered, nor a place in `besides`."""
    taken = [_box(i) for i in items if i.kind not in (JOINS, HOLDS)]
    frames = [_box(i) for i in items if i.kind == ItemKind.FRAME]
    found: list[Box] = []
    if frame is not None:
        # Another frame within this one would take the note over.
        inner = [b for b in frames if b != _box(frame) and b.w * b.h < frame.w * frame.h]
        found = _in_frame(_box(frame), [*taken, *inner, *besides], count)
    everything = [*taken, *frames]
    if len(found) < count and near is not None:
        beside = _grid(near.x + near.w + 3 * GAP, near.y)
        found += _free(beside, [*everything, *besides, *found], count - len(found))
    if len(found) < count:
        right = max((b.x + b.w for b in everything), default=-3 * GAP) + 3 * GAP
        top = min((b.y for b in everything), default=0)
        if right + COLUMNS * (NOTE_SIZE + GAP) > PLACE_MAX:  # at the edge: below instead
            right = min(min(b.x for b in everything), PLACE_MAX - COLUMNS * (NOTE_SIZE + GAP))
            top = max(b.y + b.h for b in everything) + 3 * GAP
        found += _free(_grid(right, top), [*everything, *besides, *found], count - len(found))
    corner = Box(PLACE_MAX, PLACE_MAX)  # no room left at all: there, over one another
    return [*found, *[corner] * (count - len(found))]


def _free(places: Iterator[Box], taken: list[Box], count: int) -> list[Box]:
    found: list[Box] = []
    for _, box in zip(range(LOOKED_AT), places, strict=False):
        if len(found) == count:
            break
        inside = box.x <= PLACE_MAX and box.y <= PLACE_MAX
        if inside and not any(box.meets(other) for other in taken):
            found.append(box)
    return found


def _grid(left: int, top: int) -> Iterator[Box]:
    step = NOTE_SIZE + GAP
    for n in range(LOOKED_AT):
        yield Box(left + n % COLUMNS * step, top + n // COLUMNS * step)


def _in_frame(frame: Box, taken: list[Box], count: int) -> list[Box]:
    """Row by row, each from the left, past whatever lies in the way."""
    found: list[Box] = []
    last = min(frame.x + frame.w - NOTE_SIZE, PLACE_MAX)
    for y in range(frame.y + 2 * GAP, frame.y + frame.h - NOTE_SIZE + 1, NOTE_SIZE + GAP):
        row = Box(frame.x, y, frame.w)
        in_the_way = [box for box in taken if box.meets(row)]
        x = frame.x + GAP
        while x <= last and y <= PLACE_MAX and len(found) < count:
            here = Box(x, y)
            ends = [box.x + box.w for box in in_the_way if box.meets(here)]
            if not ends:
                found.append(here)
            x = max(ends, default=x + NOTE_SIZE) + GAP
    return found
