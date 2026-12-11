"""A kept conflict of a linked calendar (plan M10 decision 14, task 13b): the local
version that lost against a remote change, kept read-only for its person for 30 days
(`core/retention.py`; `conflicts.py` lists and dismisses them)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow


class CalendarSyncConflict(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_sync_conflict"
    __table_args__ = (
        Index("ix_calendar_sync_conflict_user_id", "user_id", "created_at"),
        Index("ix_calendar_sync_conflict_account_id", "account_id"),
        Index("ix_calendar_sync_conflict_created_at", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    # The event that lost (none once it is gone: a remote deletion won).
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar_event.id", ondelete="SET NULL")
    )
    remote_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # The local version as it stood (`canonical.kept`): its series and overrides.
    kept: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
