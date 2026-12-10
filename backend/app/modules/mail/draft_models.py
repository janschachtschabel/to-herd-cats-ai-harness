"""Drafts of a mailbox (plan M11 decision 15, task 13): `mail_draft` lies in the system,
never at the provider, and goes with its mailbox (`ON DELETE CASCADE`).

- `author_type`/`author_id`: who wrote it (a person; an agent from task 19).
- `to`, `cc`: JSONB lists of `{name, address}`, together at most `MAX_RECIPIENTS` (50);
  `subject` at most 500 characters, `text` (plain text only) at most 100,000; a reply's
  `in_reply_to` and `references` (at most 20); `thread`, Gmail's thread of the mail
  replied to (None for IMAP and new mails).
- `message_id`: made when the draft is made; a send and a resend carry it.
- `state`: `draft` → `sending` (committed before anything is sent) → `sent`, `failed`
  (surely nothing went out) or it stays `sending` (the outcome unknown); `discarded`.
  `sending_at` is when the last send began (the limits count from it, unknown
  outcomes included); `ended_at` when it was sent or discarded (both go 30 days
  after, `core/retention.py`); `last_code` the failure's or the sent copy's code.
- `version`: every change raises it, a send's states too (decision 15: the version is
  what a release binds, task 19).

Nothing of a draft (addresses, subject, text) goes into a log, an audit, an outbox or
a metric (I1)."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, Timestamps, UuidPk
from app.modules.mail.outgoing import MAX_RECIPIENTS

SUBJECT_MAX = 500
TEXT_MAX = 100_000
MAX_REFERENCES = 20
ID_MAX = 250  # `mime/headers.MAX_ID`
THREAD_MAX = 32  # Gmail's id form
CODE_MAX = 64


class DraftState(StrEnum):
    DRAFT = "draft"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    DISCARDED = "discarded"


EDITABLE = frozenset({DraftState.DRAFT, DraftState.FAILED})
OPEN = frozenset({DraftState.DRAFT, DraftState.FAILED, DraftState.SENDING})
ENDED = frozenset({DraftState.SENT, DraftState.DISCARDED})

RECIPIENTS = (
    "jsonb_typeof(\"to\") = 'array' AND jsonb_typeof(cc) = 'array'"
    f' AND jsonb_array_length("to") + jsonb_array_length(cc) <= {MAX_RECIPIENTS}'
)
REFERENCES = (
    "jsonb_typeof(\"references\") = 'array'"
    f' AND jsonb_array_length("references") <= {MAX_REFERENCES}'
)


class MailDraft(UuidPk, OrgScoped, Timestamps, Base):
    __tablename__ = "mail_draft"
    __table_args__ = (
        CheckConstraint(
            "state IN ('draft', 'sending', 'sent', 'failed', 'discarded')", name="state"
        ),
        CheckConstraint("author_type IN ('user', 'agent')", name="author_type"),
        CheckConstraint(f"char_length(subject) <= {SUBJECT_MAX}", name="subject"),
        CheckConstraint(f"char_length(text) <= {TEXT_MAX}", name="text"),
        CheckConstraint(RECIPIENTS, name="recipients"),
        CheckConstraint(REFERENCES, name="references"),
        CheckConstraint("(state IN ('sent', 'discarded')) = (ended_at IS NOT NULL)", name="ended"),
        CheckConstraint("state <> 'sending' OR sending_at IS NOT NULL", name="sending_at"),
        Index("ix_mail_draft_mailbox_id_id", "mailbox_id", "id"),
        Index("ix_mail_draft_mailbox_id_sending_at", "mailbox_id", "sending_at"),
        Index(
            "ix_mail_draft_ended_at", "ended_at", postgresql_where=sql_text("ended_at IS NOT NULL")
        ),
    )

    mailbox_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("mailbox.id", ondelete="CASCADE"), nullable=False
    )
    author_type: Mapped[str] = mapped_column(String(16), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    to: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    cc: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    subject: Mapped[str] = mapped_column(String(SUBJECT_MAX), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    in_reply_to: Mapped[str | None] = mapped_column(String(ID_MAX))
    references: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    thread: Mapped[str | None] = mapped_column(String(THREAD_MAX))
    message_id: Mapped[str] = mapped_column(String(ID_MAX), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default=DraftState.DRAFT)
    sending_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_code: Mapped[str | None] = mapped_column(String(CODE_MAX))
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=sql_text("1")
    )
