"""What a person keeps at hand: pages and tickets, hers alone."""

import uuid
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk


class TargetKind(StrEnum):
    PAGE = "page"
    TICKET = "ticket"


class Favorite(UuidPk, OrgScoped, Base):
    """Goes with the person and with what it names."""

    __tablename__ = "favorite"
    __table_args__ = (
        CheckConstraint("num_nonnulls(page_id, ticket_id) = 1", name="target"),
        UniqueConstraint("user_id", "page_id"),
        UniqueConstraint("user_id", "ticket_id"),
        Index("ix_favorite_page_id", "page_id"),
        Index("ix_favorite_ticket_id", "ticket_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE")
    )
    page_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("page.id", ondelete="CASCADE")
    )
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("work_item.id", ondelete="CASCADE")
    )


@dataclass(frozen=True, slots=True)
class Target:
    """A page or a ticket as the quick access names it."""

    kind: TargetKind
    id: uuid.UUID
    title: str
    number: int | None  # a ticket's
    space_id: uuid.UUID
    space_name: str
