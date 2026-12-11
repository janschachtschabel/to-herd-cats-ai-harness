"""A mail taken over (plan M11 decision 16, task 14): `mail_ref` keeps the bond between a
mail and the copy a person made of it, a ticket or a message of a thread. The copy is
deliberate and stays what it is; the mail itself stays at the provider (decision 2).

- `mailbox_id`: the mailbox it came from (`ON DELETE SET NULL`: a disconnected
  mailbox leaves the copy and the bond, which then opens nothing).
- `remote_id`: the provider's id of the mail in that mailbox (its fixed form, I11).
- `message_id`: the mail's `Message-ID` (at most 998 characters, None when it has
  none); `message_id_hash`: the SHA-256 (hex) of it, or of `remote:<remote_id>` for a
  mail without one (`identity_hash`). A mailbox takes one mail as at most one ticket
  (a partial unique index); a thread may hold it more than once.
- Exactly one of `ticket_id` (`work_item`) and `message_id_row` (`message`), both
  `ON DELETE CASCADE`; `space_id` always: the ticket's space or the thread's.

Nothing of the mail's content is kept here; the Message-ID is an id, never logged,
audited or answered (I1)."""

import hashlib
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow

MESSAGE_ID_MAX = 998
REMOTE_ID_MAX = 64
HASH_LENGTH = 64


def identity_hash(message_id: str | None, remote_id: str) -> str:
    """The mail's identity within its mailbox: its Message-ID, else its remote id."""
    identity = message_id if message_id else f"remote:{remote_id}"
    return hashlib.sha256(identity.encode("utf-8", "surrogatepass")).hexdigest()


class MailRef(UuidPk, OrgScoped, Base):
    __tablename__ = "mail_ref"
    __table_args__ = (
        CheckConstraint("(ticket_id IS NULL) <> (message_id_row IS NULL)", name="target"),
        CheckConstraint(f"char_length(message_id_hash) = {HASH_LENGTH}", name="hash"),
        Index(
            "uq_mail_ref_mailbox_id_message_id_hash",
            "mailbox_id",
            "message_id_hash",
            unique=True,
            postgresql_where=sql_text("ticket_id IS NOT NULL"),
        ),
        Index(
            "ix_mail_ref_mailbox_id_message_id_hash",
            "mailbox_id",
            "message_id_hash",
            postgresql_where=sql_text("message_id_row IS NOT NULL"),
        ),
        Index(
            "ix_mail_ref_mailbox_id_created_at",
            "mailbox_id",
            "created_at",
            postgresql_where=sql_text("ticket_id IS NOT NULL"),
        ),
        Index(
            "ix_mail_ref_mailbox_id_created_at_message",
            "mailbox_id",
            "created_at",
            postgresql_where=sql_text("message_id_row IS NOT NULL"),
        ),
        Index("ix_mail_ref_ticket_id_id", "ticket_id", "id"),
        Index("ix_mail_ref_message_id_row", "message_id_row"),
        Index("ix_mail_ref_space_id", "space_id"),
    )

    mailbox_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("mailbox.id", ondelete="SET NULL")
    )
    remote_id: Mapped[str] = mapped_column(String(REMOTE_ID_MAX), nullable=False)
    message_id: Mapped[str | None] = mapped_column(String(MESSAGE_ID_MAX))
    message_id_hash: Mapped[str] = mapped_column(String(HASH_LENGTH), nullable=False)
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("work_item.id", ondelete="CASCADE")
    )
    message_id_row: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("message.id", ondelete="CASCADE")
    )
    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
