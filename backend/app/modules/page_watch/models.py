"""The pages a person watches, hers alone."""

import uuid
from dataclasses import dataclass

from sqlalchemy import Boolean, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk


class PageWatch(UuidPk, OrgScoped, Base):
    """Goes with the person and with the page."""

    __tablename__ = "page_watch"
    __table_args__ = (
        UniqueConstraint("user_id", "page_id"),
        Index("ix_page_watch_page_id", "page_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE")
    )
    page_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("page.id", ondelete="CASCADE")
    )
    with_children: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


@dataclass(frozen=True, slots=True)
class WatchedAbove:
    """A page further up, watched with everything below it."""

    id: uuid.UUID
    title: str


@dataclass(frozen=True, slots=True)
class WatchState:
    watching: bool
    with_children: bool
    above: WatchedAbove | None
