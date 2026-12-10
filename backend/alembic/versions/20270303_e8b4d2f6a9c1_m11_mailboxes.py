"""m11 mailboxes (plan M11 task 11, decision 3): mail accounts of a person or a space.

- `mailbox`: one account of a person (`owner_id`) or of a team or open space
  (`space_id`), never both (check `owner`); `kind` `imap` (address, user name and both
  endpoints with their security, check `kind_fields`, `endpoints`) or `gmail` (none of
  the endpoints; the address once its first consent told it); `connector_id` (`ON
  DELETE SET NULL`: the row stays and reads as `needs_reconnect`; one mailbox per
  connector), `label`, `file_sent`, `state` (`active`, `failing`, `needs_reconnect`,
  `paused`) with `pause_code` (`switch_off`, `user_deactivated`, `failures`) exactly
  while paused, `last_code`, `route_version`, `version`.

A new table only: nothing released reads or writes it, so no check of an earlier
revision is replaced.

Revision ID: e8b4d2f6a9c1
Revises: d8f3b1a6c4e9
Create Date: 2027-03-03 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e8b4d2f6a9c1"
down_revision: str | None = "d8f3b1a6c4e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_IMAP_FIELDS = (
    "username",
    "imap_host",
    "imap_port",
    "imap_security",
    "smtp_host",
    "smtp_port",
    "smtp_security",
)
KIND_FIELDS = (
    "(kind = 'imap' AND address IS NOT NULL AND "
    + " AND ".join(f"{f} IS NOT NULL" for f in _IMAP_FIELDS)
    + ") OR (kind = 'gmail' AND "
    + " AND ".join(f"{f} IS NULL" for f in _IMAP_FIELDS)
    + ")"
)


def upgrade() -> None:
    op.create_table(
        "mailbox",
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("space_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("address", sa.String(length=254), nullable=True),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("connector_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("username", sa.String(length=254), nullable=True),
        sa.Column("imap_host", sa.String(length=253), nullable=True),
        sa.Column("imap_port", sa.Integer(), nullable=True),
        sa.Column("imap_security", sa.String(length=8), nullable=True),
        sa.Column("smtp_host", sa.String(length=253), nullable=True),
        sa.Column("smtp_port", sa.Integer(), nullable=True),
        sa.Column("smtp_security", sa.String(length=8), nullable=True),
        sa.Column("file_sent", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("pause_code", sa.String(length=16), nullable=True),
        sa.Column("last_code", sa.String(length=64), nullable=True),
        sa.Column("route_version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.CheckConstraint(
            "(owner_id IS NULL) <> (space_id IS NULL)", name=op.f("ck_mailbox_owner")
        ),
        sa.CheckConstraint("kind IN ('imap', 'gmail')", name=op.f("ck_mailbox_kind")),
        sa.CheckConstraint(
            "state IN ('active', 'failing', 'needs_reconnect', 'paused')",
            name=op.f("ck_mailbox_state"),
        ),
        sa.CheckConstraint(
            "(state = 'paused') = (pause_code IS NOT NULL) AND (pause_code IS NULL"
            " OR pause_code IN ('switch_off', 'user_deactivated', 'failures'))",
            name=op.f("ck_mailbox_pause_code"),
        ),
        sa.CheckConstraint("char_length(label) BETWEEN 1 AND 120", name=op.f("ck_mailbox_label")),
        sa.CheckConstraint(
            "char_length(address) BETWEEN 3 AND 254", name=op.f("ck_mailbox_address")
        ),
        sa.CheckConstraint(KIND_FIELDS, name=op.f("ck_mailbox_kind_fields")),
        sa.CheckConstraint(
            "imap_security IN ('tls', 'starttls') AND smtp_security IN ('tls', 'starttls')"
            " AND imap_port BETWEEN 1 AND 65535 AND smtp_port BETWEEN 1 AND 65535",
            name=op.f("ck_mailbox_endpoints"),
        ),
        sa.ForeignKeyConstraint(
            ["connector_id"],
            ["connector.id"],
            name=op.f("fk_mailbox_connector_id_connector"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_mailbox_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["app_user.id"],
            name=op.f("fk_mailbox_owner_id_app_user"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["space_id"], ["space.id"], name=op.f("fk_mailbox_space_id_space"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mailbox")),
    )
    op.create_index(op.f("ix_mailbox_org_id"), "mailbox", ["org_id"])
    op.create_index("ix_mailbox_owner_id", "mailbox", ["owner_id"])
    op.create_index("ix_mailbox_space_id", "mailbox", ["space_id"])
    op.create_index("uq_mailbox_connector_id", "mailbox", ["connector_id"], unique=True)


def downgrade() -> None:
    op.drop_table("mailbox")
