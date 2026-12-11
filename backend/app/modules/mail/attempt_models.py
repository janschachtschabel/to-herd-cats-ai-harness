"""Each send's attempt (plan M11 decision 15, review R13-3): one row per `sending.begin`
of a mailbox, whatever came of it, so a resend counts toward the day's limit like
another send (an unknown outcome may have gone out). `at` is when it began (the wall
time of `draft_reach.CLOCK`); rows go two days after (`core/retention.py`), beyond the
day the limit counts. Nothing of the mail is kept here (I1)."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk


class MailSendAttempt(UuidPk, OrgScoped, Base):
    __tablename__ = "mail_send_attempt"
    __table_args__ = (
        Index("ix_mail_send_attempt_mailbox_id_at", "mailbox_id", "at"),
        Index("ix_mail_send_attempt_at", "at"),  # the upkeep
    )

    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("mailbox.id", ondelete="CASCADE"), nullable=False
    )
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
