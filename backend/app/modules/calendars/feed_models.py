"""Outgoing iCalendar feeds (plan M10 decision 11, I16): a person's own subscription
address for another calendar client, fetched with HTTP Basic and the feed's token as
the password. A feed shows one calendar (`calendar_id`) or "Meine Termine" (NULL: the
events the person organises or is invited to), optionally as busy times alone
(`busy_only`). Only the SHA-256 of the token is stored; the clear text is shown once.
A feed is revoked by its person, or when she is deactivated (`revoked_at`); revoked
feeds stay listed for 30 days (`core/retention.py`)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow

MAX_FEEDS_PER_PERSON = 10  # feeds not revoked
DIGEST_BYTES = 32  # SHA-256


class CalendarFeed(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_feed"
    __table_args__ = (
        CheckConstraint(f"octet_length(token_hash) = {DIGEST_BYTES}", name="token_hash"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # NULL: "Meine Termine", the events the person attends, across her calendars.
    calendar_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar.id", ondelete="CASCADE"), index=True
    )
    busy_only: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    token_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    # To the minute, written at most once a minute (`feed_auth.py`).
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
