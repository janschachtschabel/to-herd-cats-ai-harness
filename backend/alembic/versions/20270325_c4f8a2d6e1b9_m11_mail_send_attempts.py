"""m11 mail send attempts (review M11 task 13, R13-1 and R13-3).

- `mail_draft.state` takes `unknown`: a send whose outcome is unknown no longer stays
  `sending`, which now means only "a send is running". The check is replaced by the
  old list plus `unknown` (`contract_of`, plan M11 Global Constraints): every row valid
  before stays valid. A `sending` row with a code (an unknown outcome of the code
  before) becomes `unknown`.
- `mail_send_attempt`: one row per send begun (mailbox, when), counted by the day's
  limit; rows go after two days (`core/retention.py`).

`mail_draft` and the new table are unknown to the previous release (1.0.0).

Revision ID: c4f8a2d6e1b9
Revises: b9e4c2a7d5f1
Create Date: 2027-03-25 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c4f8a2d6e1b9"
down_revision: str | None = "b9e4c2a7d5f1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

_OLD = "state IN ('draft', 'sending', 'sent', 'failed', 'discarded')"
_NEW = "state IN ('draft', 'sending', 'sent', 'failed', 'unknown', 'discarded')"


def _state(condition: str) -> None:
    op.drop_constraint(op.f("ck_mail_draft_state"), "mail_draft", type_="check")
    op.create_check_constraint(op.f("ck_mail_draft_state"), "mail_draft", condition)


def upgrade() -> None:
    _state(_NEW)
    op.execute(
        "UPDATE mail_draft SET state = 'unknown' WHERE state = 'sending' AND last_code IS NOT NULL"
    )
    op.create_table(
        "mail_send_attempt",
        sa.Column("mailbox_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["mailbox_id"],
            ["mailbox.id"],
            name=op.f("fk_mail_send_attempt_mailbox_id_mailbox"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_mail_send_attempt_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mail_send_attempt")),
    )
    op.create_index(op.f("ix_mail_send_attempt_org_id"), "mail_send_attempt", ["org_id"])
    op.create_index(
        "ix_mail_send_attempt_mailbox_id_at", "mail_send_attempt", ["mailbox_id", "at"]
    )
    op.create_index("ix_mail_send_attempt_at", "mail_send_attempt", ["at"])


def downgrade() -> None:
    op.drop_table("mail_send_attempt")
    op.execute("UPDATE mail_draft SET state = 'sending' WHERE state = 'unknown'")
    _state(_OLD)
