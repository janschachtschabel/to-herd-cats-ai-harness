"""An admin's look into a direct message (`dm_inspection`, spec 5.5); the conversations
themselves: `models.py`."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

MAX_REASON_CHARS = 500


class DmInspection(UuidPk, OrgScoped, Base):
    """An admin's read-only look into a direct message (spec 5.5): with a reason, for a
    limited time, recorded in the audit log, shown to the participants."""

    __tablename__ = "dm_inspection"
    __table_args__ = (
        CheckConstraint(f"char_length(reason) <= {MAX_REASON_CHARS}", name="reason_length"),
        CheckConstraint("expires_at > granted_at", name="expiry"),
        Index("ix_dm_inspection_conversation_id", "conversation_id"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("conversation.id", ondelete="CASCADE"), nullable=False
    )
    admin_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id"), nullable=False
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
