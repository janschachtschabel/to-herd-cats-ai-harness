"""A person's key for one space's vault (spec 2026-12-25-obsidian): the Obsidian plugin
on one of her devices reads and writes the space with it, with her rights as they are at
each call. Only the SHA-256 of the key is stored; the clear text is shown once. A key
ends when she revokes it, when she is deactivated or made a guest and when the
organisation switches Obsidian off (`revoked_at`); ended ones stay listed for 30 days
(`core/retention.py`)."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, LargeBinary, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow

MAX_PER_PERSON = 10  # connections not revoked
MAX_NAME_CHARS = 100
DIGEST_BYTES = 32  # SHA-256


class ObsidianConnection(UuidPk, OrgScoped, Base):
    __tablename__ = "obsidian_connection"
    __table_args__ = (
        CheckConstraint(f"octet_length(token_hash) = {DIGEST_BYTES}", name="token_hash"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("space.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(MAX_NAME_CHARS), nullable=False)  # the device
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    # To the minute, written at most once a minute (`auth.py`).
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
