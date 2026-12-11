"""m11 mail refs (plan M11 task 14, decision 16): a mail taken over as a ticket or a
message of a thread.

- `mail_ref`: the mailbox (`SET NULL`), the remote id, the Message-ID and the hash of
  the mail's identity, exactly one of a ticket and a message (both `CASCADE`), the
  space; one ticket per mailbox and mail (a partial unique index).
- `mail_draft.mail_ref_id` (`SET NULL`): a reply written from such a ticket.

Both are unknown to the previous release (1.0.0): only added.

Revision ID: d7a3f9c1b5e2
Revises: c4f8a2d6e1b9
Create Date: 2027-03-26 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d7a3f9c1b5e2"
down_revision: str | None = "c4f8a2d6e1b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mail_ref",
        sa.Column("mailbox_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("remote_id", sa.String(length=64), nullable=False),
        sa.Column("message_id", sa.String(length=998), nullable=True),
        sa.Column("message_id_hash", sa.String(length=64), nullable=False),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("message_id_row", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "(ticket_id IS NULL) <> (message_id_row IS NULL)", name=op.f("ck_mail_ref_target")
        ),
        sa.CheckConstraint("char_length(message_id_hash) = 64", name=op.f("ck_mail_ref_hash")),
        sa.ForeignKeyConstraint(
            ["mailbox_id"],
            ["mailbox.id"],
            name=op.f("fk_mail_ref_mailbox_id_mailbox"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["work_item.id"],
            name=op.f("fk_mail_ref_ticket_id_work_item"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["message_id_row"],
            ["message.id"],
            name=op.f("fk_mail_ref_message_id_row_message"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"], ["space.id"], name=op.f("fk_mail_ref_space_id_space"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_mail_ref_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mail_ref")),
    )
    op.create_index(op.f("ix_mail_ref_org_id"), "mail_ref", ["org_id"])
    op.create_index(
        "uq_mail_ref_mailbox_id_message_id_hash",
        "mail_ref",
        ["mailbox_id", "message_id_hash"],
        unique=True,
        postgresql_where=sa.text("ticket_id IS NOT NULL"),
    )
    op.create_index("ix_mail_ref_ticket_id_id", "mail_ref", ["ticket_id", "id"])
    op.create_index("ix_mail_ref_message_id_row", "mail_ref", ["message_id_row"])
    op.create_index("ix_mail_ref_space_id", "mail_ref", ["space_id"])
    op.add_column(
        "mail_draft", sa.Column("mail_ref_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.create_foreign_key(
        op.f("fk_mail_draft_mail_ref_id_mail_ref"),
        "mail_draft",
        "mail_ref",
        ["mail_ref_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_mail_draft_mail_ref_id",
        "mail_draft",
        ["mail_ref_id"],
        postgresql_where=sa.text("mail_ref_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_mail_draft_mail_ref_id", table_name="mail_draft")
    op.drop_constraint(op.f("fk_mail_draft_mail_ref_id_mail_ref"), "mail_draft", type_="foreignkey")
    op.drop_column("mail_draft", "mail_ref_id")
    op.drop_table("mail_ref")
