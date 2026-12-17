"""Drafts of a mailbox (plan M11 decision 15, task 13): `mail_draft` lies in the system,
never at the provider, and goes with its mailbox (`ON DELETE CASCADE`).

- `author_type`/`author_id`: who wrote it (a person; an agent from task 19).
- `to`, `cc`: JSONB lists of `{name, address}`, together at most `MAX_RECIPIENTS` (50);
  `subject` at most 500 characters, `text` (plain text only) at most 100,000; a reply's
  `in_reply_to` and `references` (at most 20); `thread`, Gmail's thread of the mail
  replied to (None for IMAP and new mails).
- `message_id`: made when the draft is made; a send and a resend carry it.
- `state`: `draft` → `sending` (committed before anything is sent; it means only "a
  send is running") → `sent`, `failed` (surely nothing went out) or `unknown` (it may
  have gone, review R13-1); `discarded`. A `sending` row whose `sending_at` lies
  `SEND_STALE` back (longer than any send can take: its worker was lost) counts as
  `unknown` wherever it is read (`state_at`). `sending_at` is when the last send
  began; each send's attempt is a row of `mail_send_attempt` (the limits count them,
  R13-3); `ended_at` when it was sent or discarded (both go 30 days after,
  `core/retention.py`); `last_code` the failure's or the sent copy's code.
- `mail_ref_id`: the mail taken over that a reply from its ticket answers (task 14;
  `ON DELETE SET NULL`); task 15b finds the ticket of a mail that answers the draft
  through it.
- `run_id`: the agent's run that wrote it (`author_type` `agent`, task 19's
  `draft_mail`; no foreign key): a run writes at most `mail_writing.MAX_DRAFTS` (10) drafts,
  counted by it (`DraftRepository.of_run`).
- `version`: every change raises it, a send's states too (decision 15: the version is
  what a release binds, task 19).

Nothing of a draft (addresses, subject, text) goes into a log, an audit, an outbox or
a metric (I1)."""

import uuid
from datetime import datetime, timedelta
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
# Longer than any send can take: the gate's wait (10 s), the send's call (30 s) and the
# sent copy's call (30 s), with a margin (`tests/test_mail_send_states.py`).
SEND_STALE = timedelta(minutes=2)


class DraftState(StrEnum):
    DRAFT = "draft"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    UNKNOWN = "unknown"
    DISCARDED = "discarded"


EDITABLE = frozenset({DraftState.DRAFT, DraftState.FAILED})
RESENDABLE = frozenset({DraftState.UNKNOWN, DraftState.FAILED})
OPEN = frozenset({DraftState.DRAFT, DraftState.FAILED, DraftState.SENDING, DraftState.UNKNOWN})
ENDED = frozenset({DraftState.SENT, DraftState.DISCARDED})
STATES = "state IN ('draft', 'sending', 'sent', 'failed', 'unknown', 'discarded')"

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
        CheckConstraint(STATES, name="state"),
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
        Index(
            "ix_mail_draft_mail_ref_id",
            "mail_ref_id",
            postgresql_where=sql_text("mail_ref_id IS NOT NULL"),
        ),
        Index("ix_mail_draft_run_id", "run_id", postgresql_where=sql_text("run_id IS NOT NULL")),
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
    mail_ref_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("mail_ref.id", ondelete="SET NULL")
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True))


def stale(draft: MailDraft, now: datetime) -> bool:
    """A `sending` row no send can still be running for (its worker was lost)."""
    return (
        draft.state == DraftState.SENDING
        and draft.sending_at is not None
        and draft.sending_at <= now - SEND_STALE
    )


def state_at(draft: MailDraft, now: datetime) -> DraftState:
    """The draft's state as read at `now`: a stale `sending` one is `unknown`."""
    return DraftState.UNKNOWN if stale(draft, now) else DraftState(draft.state)
