"""What lies on a board: notes, free text, frames and the connections between them, one row
each, so that every one has its author, its version and can be read by an AI member. What is
inside a frame follows from where it lies (`arrange.py`) and is stored nowhere."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import (
    text as sql,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, Timestamps
from app.core.principal import PrincipalType

MAX_ELEMENTS = 1_000  # notes, texts and frames of a board, deleted ones not counted
MAX_CONNECTIONS = 2_000
MAX_IMAGES = 100  # of the elements
TEXT_MAX = 2_000
LABEL_MAX = 200  # a frame's name, a connection's words, what a picture shows
PLACE_MAX = 1_000_000  # x and y, either way
SIZE_MIN, SIZE_MAX = 20, 20_000
LAYER_MAX = 1_000_000
SLIDE_MAX = MAX_ELEMENTS
# What a sticker may be; the browser's list is held to it (`test_board_stickers.py`).
STICKERS = tuple("👍 👎 ⭐ ❤️ ✅ ❌ ❓ ❗ 💡 🔥 🎉 😀 😂 😍 🤔 😮 😢 😡 👏 🚀".split())


class ItemKind(StrEnum):
    NOTE = "note"
    TEXT = "text"
    FRAME = "frame"
    CONNECTION = "connection"
    STICKER = "sticker"  # one sign of `STICKERS`
    IMAGE = "image"  # its picture: `image_models.BoardImage`


class ItemColor(StrEnum):
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    PINK = "pink"
    ORANGE = "orange"
    GREY = "grey"


def _one_of(values: type[StrEnum]) -> str:
    return ", ".join(f"'{v.value}'" for v in values)


class BoardItem(OrgScoped, Timestamps, Base):
    """`id` is made by whoever makes the item, so a request sent twice makes nothing twice.
    `suggested`: an AI member put it there and nobody has taken it over yet. `revision`: the
    board's when this row last changed, deleting included; a deleted row stays 30 days."""

    __tablename__ = "board_item"
    __table_args__ = (
        CheckConstraint(f"kind IN ({_one_of(ItemKind)})", name="kind"),
        CheckConstraint(f"color IN ({_one_of(ItemColor)})", name="color"),
        CheckConstraint(
            "(kind = 'connection') = (source_id IS NOT NULL AND target_id IS NOT NULL)"
            " AND (source_id IS NULL) = (target_id IS NULL)",
            name="ends",
        ),
        CheckConstraint("source_id <> target_id", name="not_itself"),
        CheckConstraint("char_length(text) <= 2000", name="text_length"),
        UniqueConstraint("board_id", "id"),  # what a connection's ends refer to
        ForeignKeyConstraint(
            ["board_id", "source_id"],
            ["board_item.board_id", "board_item.id"],
            name="fk_board_item_source",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["board_id", "target_id"],
            ["board_item.board_id", "board_item.id"],
            name="fk_board_item_target",
            ondelete="CASCADE",
        ),
        Index("uq_board_item_revision", "board_id", "revision", unique=True),
        Index("ix_board_item_source", "board_id", "source_id"),
        Index("ix_board_item_target", "board_id", "target_id"),
        Index(
            "ix_board_item_deleted_at", "deleted_at", postgresql_where=sql("deleted_at IS NOT NULL")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    board_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("board.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[ItemKind] = mapped_column(String(16), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    color: Mapped[ItemColor] = mapped_column(String(16), nullable=False)
    x: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    y: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    w: Mapped[int] = mapped_column(Integer, nullable=False, default=SIZE_MIN)
    h: Mapped[int] = mapped_column(Integer, nullable=False, default=SIZE_MIN)
    z: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # A frame's place when the frames are played one after the other; 0: as it lies.
    slide: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=sql("0"))
    source_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    target_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    author_type: Mapped[PrincipalType] = mapped_column(String(16), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    run_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    suggested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=sql("false")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
