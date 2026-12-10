"""m11 mail drafts (plan M11 task 13, decision 15): drafts of a mailbox, kept here and
never at the provider.

- `mail_draft`: a mailbox's draft (`ON DELETE CASCADE`: drafts go with their mailbox),
  its author (`author_type`, `author_id`), To and Cc (JSONB arrays of `{name,
  address}`, together at most 50), `subject` (≤ 500), `text` (plain text, ≤ 100,000),
  a reply's `in_reply_to`, `references` (≤ 20) and Gmail's `thread`, the
  `message_id` made with it, `state` (`draft`, `sending`, `sent`, `failed`,
  `discarded`), `sending_at` (when the last send began: the limits count from it),
  `ended_at` (sent or discarded: the row goes 30 days after), `last_code` and
  `version`.

A new table only: nothing released reads or writes it, so no check of an earlier
revision is replaced.

Revision ID: b9e4c2a7d5f1
Revises: a3d7f1c9e5b2
Create Date: 2027-03-18 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b9e4c2a7d5f1"
down_revision: str | None = "a3d7f1c9e5b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_RECIPIENTS = (
    "jsonb_typeof(\"to\") = 'array' AND jsonb_typeof(cc) = 'array'"
    ' AND jsonb_array_length("to") + jsonb_array_length(cc) <= 50'
)
_REFERENCES = 'jsonb_typeof("references") = \'array\' AND jsonb_array_length("references") <= 20'


def upgrade() -> None:
    op.create_table(
        "mail_draft",
        sa.Column("mailbox_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("author_type", sa.String(length=16), nullable=False),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("to", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("cc", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("subject", sa.String(length=500), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("in_reply_to", sa.String(length=250), nullable=True),
        sa.Column("references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("thread", sa.String(length=32), nullable=True),
        sa.Column("message_id", sa.String(length=250), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("sending_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_code", sa.String(length=64), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('draft', 'sending', 'sent', 'failed', 'discarded')",
            name=op.f("ck_mail_draft_state"),
        ),
        sa.CheckConstraint(
            "author_type IN ('user', 'agent')", name=op.f("ck_mail_draft_author_type")
        ),
        sa.CheckConstraint("char_length(subject) <= 500", name=op.f("ck_mail_draft_subject")),
        sa.CheckConstraint("char_length(text) <= 100000", name=op.f("ck_mail_draft_text")),
        sa.CheckConstraint(_RECIPIENTS, name=op.f("ck_mail_draft_recipients")),
        sa.CheckConstraint(_REFERENCES, name=op.f("ck_mail_draft_references")),
        sa.CheckConstraint(
            "(state IN ('sent', 'discarded')) = (ended_at IS NOT NULL)",
            name=op.f("ck_mail_draft_ended"),
        ),
        sa.CheckConstraint(
            "state <> 'sending' OR sending_at IS NOT NULL", name=op.f("ck_mail_draft_sending_at")
        ),
        sa.ForeignKeyConstraint(
            ["mailbox_id"],
            ["mailbox.id"],
            name=op.f("fk_mail_draft_mailbox_id_mailbox"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_mail_draft_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mail_draft")),
    )
    op.create_index(op.f("ix_mail_draft_org_id"), "mail_draft", ["org_id"])
    op.create_index("ix_mail_draft_mailbox_id_id", "mail_draft", ["mailbox_id", "id"])
    op.create_index(
        "ix_mail_draft_mailbox_id_sending_at", "mail_draft", ["mailbox_id", "sending_at"]
    )
    op.create_index(
        "ix_mail_draft_ended_at",
        "mail_draft",
        ["ended_at"],
        postgresql_where=sa.text("ended_at IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_table("mail_draft")
