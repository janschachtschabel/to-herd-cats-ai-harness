"""Whiteboards (spec 2026-12-30-whiteboard): a board belongs to one space, whose rights are
its rights; what lies on it is `item_models.BoardItem`. `BoardSetting` is the organisation's
switch: on where no row says otherwise (Jan, 31 Dec 2026)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, Timestamps, UuidPk
from app.core.principal import PrincipalType

MAX_BOARDS = 100  # not deleted, per space (`service.create`, under the space's row lock)
TITLE_MAX = 200


class Board(UuidPk, OrgScoped, Timestamps, Base):
    """`version` counts changes of the board itself (title, lock), `revision` those of what
    lies on it: raised under this row's lock, so whoever saw a revision has every earlier one
    before their eyes too. A deleted board is gone for everyone (404) and comes back only with
    `service.restore`; its row goes after 30 days."""

    __tablename__ = "board"
    __table_args__ = (
        Index("ix_board_space_id", "space_id", "id"),
        Index("ix_board_deleted_at", "deleted_at", postgresql_where=text("deleted_at IS NOT NULL")),
    )

    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(TITLE_MAX), nullable=False)
    no_ai: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_by_type: Mapped[PrincipalType] = mapped_column(String(16), nullable=False)
    created_by_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BoardSetting(Base):
    __tablename__ = "board_setting"

    org_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organization.id", ondelete="CASCADE"), primary_key=True
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
