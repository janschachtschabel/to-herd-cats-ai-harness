"""A board in words, and room on it for new notes; pure.

A note is in the smallest frame that holds its middle. Read is frame by frame, from top left
to bottom right, then what is in no frame, then what is joined with what."""

from collections.abc import Collection, Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.boards.item_models import PLACE_MAX, ItemKind

NOTE_SIZE = 200
GAP = 20
COLUMNS = 4  # of new notes in no frame
LOOKED_AT = 400  # places tried before going below everything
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


def frame_of(item: Item, frames: Sequence[Item]) -> Item | None:
    middle_x, middle_y = item.x + item.w / 2, item.y + item.h / 2
    around = [f for f in frames if f.x <= middle_x <= f.x + f.w and f.y <= middle_y <= f.y + f.h]
    return min(around, key=lambda f: (f.w * f.h, f.id), default=None)


def as_text(items: Collection[Item]) -> str:
    frames = _by_place([i for i in items if i.kind == ItemKind.FRAME])
    words = _by_place([i for i in items if i.kind in (ItemKind.NOTE, ItemKind.TEXT)])
    within: dict[UUID | None, list[Item]] = {}
    for item in words:
        frame = frame_of(item, frames)
        within.setdefault(frame.id if frame else None, []).append(item)
    parts = [
        _section(f"## Frame {_name(f)} (id={f.id}{_mark(f)})", within.get(f.id, [])) for f in frames
    ]
    if loose := within.get(None):
        parts.append(_section("## In no frame" if frames else "## Notes", loose))
    known = {i.id: i for i in items if i.kind != ItemKind.CONNECTION}
    joined = [
        f"- {_name(known[c.source_id])} → {_name(known[c.target_id])}"
        + (f": {c.text!r}" if c.text else "")
        + (" (suggestion)" if c.suggested else "")
        for c in items
        if c.source_id in known and c.target_id in known
    ]
    if joined:
        parts.append(_section("## Connections", joined))
    return "\n\n".join(parts) or "(the board is empty)"


def _section(head: str, lines: Sequence[Item | str]) -> str:
    said = [line if isinstance(line, str) else _line(line) for line in lines]
    return "\n".join([head, *(said or ["(empty)"])])


def _line(item: Item) -> str:
    text = item.text.replace("\n", "\n  ") or "(empty)"
    return f"- {item.kind} id={item.id}{_mark(item)}: {text}"


def _mark(item: Item) -> str:
    return " (suggestion)" if item.suggested else ""


def _name(item: Item) -> str:
    flat = " ".join(item.text.split())
    if not flat:
        return f"(empty {item.kind} id={item.id})"
    return repr(flat if len(flat) <= NAMED else flat[: NAMED - 1] + "…")


def place(
    items: Collection[Item], count: int, *, frame: Item | None = None, near: Item | None = None
) -> list[Box]:
    """Free places for `count` notes: in the frame while it has room, else beside `near`,
    else to the right of everything. Nothing there is covered."""
    taken = [_box(i) for i in items if i.kind in (ItemKind.NOTE, ItemKind.TEXT)]
    frames = [_box(i) for i in items if i.kind == ItemKind.FRAME]
    found: list[Box] = []
    if frame is not None:
        # Another frame within this one would take the note over.
        inner = [b for b in frames if b != _box(frame) and b.w * b.h < frame.w * frame.h]
        found = _free(_in_frame(_box(frame)), [*taken, *inner], count)
    everything = [*taken, *frames]
    if len(found) < count and near is not None:
        beside = _grid(near.x + near.w + 3 * GAP, near.y)
        found += _free(beside, [*everything, *found], count - len(found))
    if len(found) < count:
        right = max((b.x + b.w for b in everything), default=-3 * GAP) + 3 * GAP
        top = min((b.y for b in everything), default=0)
        if right + COLUMNS * (NOTE_SIZE + GAP) > PLACE_MAX:  # at the edge: below instead
            right = min(min(b.x for b in everything), PLACE_MAX - COLUMNS * (NOTE_SIZE + GAP))
            top = max(b.y + b.h for b in everything) + 3 * GAP
        found += _free(_grid(right, top), [*everything, *found], count - len(found))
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


def _in_frame(frame: Box) -> Iterator[Box]:
    step = NOTE_SIZE + GAP
    for y in range(frame.y + 2 * GAP, frame.y + frame.h - NOTE_SIZE + 1, step):
        for x in range(frame.x + GAP, frame.x + frame.w - NOTE_SIZE + 1, step):
            yield Box(x, y)
