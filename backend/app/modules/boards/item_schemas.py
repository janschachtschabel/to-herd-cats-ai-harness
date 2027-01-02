"""What a change of a board's contents names, and what the board answers. Several changes go
in one request and hold together or not at all."""

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.plain_text import one_line, paragraphs
from app.modules.boards.item_models import (
    LABEL_MAX,
    LAYER_MAX,
    PLACE_MAX,
    SIZE_MAX,
    SIZE_MIN,
    SLIDE_MAX,
    STICKERS,
    TEXT_MAX,
    BoardItem,
    ItemColor,
    ItemKind,
)
from app.modules.boards.vote_models import Counted, VoteSymbol

WORDS_REFUSED = f"at most {LABEL_MAX} characters, a sticker one of the signs"
ONLY_FRAMES = "only a frame has a place in the order of playing"
MAX_CHANGES = 200  # in one request, all kinds together

Place = Annotated[int, Field(ge=-PLACE_MAX, le=PLACE_MAX)]
Size = Annotated[int, Field(ge=SIZE_MIN, le=SIZE_MAX)]
Layer = Annotated[int, Field(ge=-LAYER_MAX, le=LAYER_MAX)]
Slide = Annotated[int, Field(ge=0, le=SLIDE_MAX)]
Words = Annotated[str, StringConstraints(max_length=TEXT_MAX)]


def fitting(kind: ItemKind, text: str) -> str | None:
    """The words as stored: a frame's, a connection's and a picture's are one short line, a
    sticker's one sign. None: too long, or no such sign."""
    if kind == ItemKind.STICKER:
        return text if text in STICKERS else None
    if kind in (ItemKind.FRAME, ItemKind.CONNECTION, ItemKind.IMAGE):
        label = one_line(text)
        return label if len(label) <= LABEL_MAX else None
    return paragraphs(text)


class ItemMade(BaseModel):
    """An item to be, of any kind."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    kind: ItemKind
    text: Words = ""
    color: ItemColor = ItemColor.YELLOW
    x: Place = 0
    y: Place = 0
    w: Size = 200
    h: Size = 200
    z: Layer = 0
    slide: Slide = 0
    source_id: uuid.UUID | None = None
    target_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _ends_and_words(self) -> Self:
        connects = self.kind == ItemKind.CONNECTION
        if connects != (self.source_id is not None) or connects != (self.target_id is not None):
            raise ValueError("a connection, and only one, has a source and a target")
        if connects and self.source_id == self.target_id:
            raise ValueError("a connection joins two items")
        if self.slide and self.kind != ItemKind.FRAME:
            raise ValueError(ONLY_FRAMES)
        words = fitting(self.kind, self.text)
        if words is None:
            raise ValueError(WORDS_REFUSED)
        self.text = words
        return self


class ItemNew(ItemMade):
    """`id` is made by the sender, so the same request sent again makes nothing twice (409
    `board.item_exists`). A connection has its two ends and no place of its own. A picture
    comes with its file (`POST …/images`), never here."""

    @model_validator(mode="after")
    def _no_picture(self) -> Self:
        if self.kind == ItemKind.IMAGE:
            raise ValueError("a picture is made by its upload")
        return self


class ItemRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    version: int


class ItemChange(ItemRef):
    """Fields left out (or null) stay as they are. `suggested: false` takes an AI member's
    suggestion over; nothing makes one a suggestion again.
    `slide` is a frame's alone, `source_id` and `target_id` a connection's."""

    text: Words | None = None
    color: ItemColor | None = None
    x: Place | None = None
    y: Place | None = None
    w: Size | None = None
    h: Size | None = None
    z: Layer | None = None
    slide: Slide | None = None
    source_id: uuid.UUID | None = None
    target_id: uuid.UUID | None = None
    suggested: Literal[False] | None = None

    def values(self) -> dict[str, object]:
        fields = self.model_dump(exclude={"id", "version"}, exclude_none=True)
        return dict(fields)


class BoardChanges(BaseModel):
    """`restore`: ids of deleted items to bring back, each with the connections that went with
    it; one that is there already stays, a connection whose other end is gone stays away."""

    model_config = ConfigDict(extra="forbid")

    create: list[ItemNew] = Field(default=[], max_length=MAX_CHANGES)
    update: list[ItemChange] = Field(default=[], max_length=MAX_CHANGES)
    delete: list[ItemRef] = Field(default=[], max_length=MAX_CHANGES)
    restore: list[uuid.UUID] = Field(default=[], max_length=MAX_CHANGES)

    @model_validator(mode="after")
    def _each_once(self) -> Self:
        ids = [new.id for new in self.create]
        ids += [ref.id for ref in (*self.update, *self.delete)] + self.restore
        if not 1 <= len(ids) <= MAX_CHANGES:
            raise ValueError(f"between 1 and {MAX_CHANGES} changes")
        if len(set(ids)) != len(ids):
            raise ValueError("an item is named twice")
        return self


class ItemAuthor(BaseModel):
    """`name` is null for whom the reader may not name (another person's own agent)."""

    type: str
    id: uuid.UUID
    name: str | None


class VotesOut(BaseModel):
    """`mine`: the reader is among them. Who else is, nobody is told."""

    symbol: VoteSymbol
    count: int
    mine: bool


class BoardItemOut(BaseModel):
    id: uuid.UUID
    kind: ItemKind
    text: str
    color: ItemColor
    x: int
    y: int
    w: int
    h: int
    z: int
    slide: int
    source_id: uuid.UUID | None
    target_id: uuid.UUID | None
    author: ItemAuthor
    votes: list[VotesOut]  # in the order of the symbols; one without a vote is left out
    suggested: bool
    deleted: bool
    version: int
    revision: int
    updated_at: datetime

    @classmethod
    def of(cls, item: BoardItem, name: str | None, votes: Sequence[Counted] = ()) -> "BoardItemOut":
        """A deleted one without its words: it is only told that it is gone."""
        gone = item.deleted_at is not None
        return cls(
            id=item.id,
            kind=ItemKind(item.kind),
            text="" if gone else item.text,
            color=ItemColor(item.color),
            x=item.x,
            y=item.y,
            w=item.w,
            h=item.h,
            z=item.z,
            slide=item.slide,
            source_id=item.source_id,
            target_id=item.target_id,
            author=ItemAuthor(type=item.author_type, id=item.author_id, name=name),
            votes=[]
            if gone
            else [VotesOut(symbol=v.symbol, count=v.count, mine=v.mine) for v in votes],
            suggested=item.suggested,
            deleted=gone,
            version=item.version,
            revision=item.revision,
            updated_at=item.updated_at,
        )


class BoardItemsOut(BaseModel):
    """`revision`: the board's as this was read. `more`: ask again with the last item's
    revision as `since`. An answer to a change has every item it touched, never `more`; its
    `revision` is no place to ask on from: others may have changed something in between."""

    items: list[BoardItemOut]
    revision: int
    more: bool
