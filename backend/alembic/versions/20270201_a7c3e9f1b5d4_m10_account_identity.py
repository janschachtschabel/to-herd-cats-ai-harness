"""m10 account identity and Google sync (plan M10 task 14, its review): the account a
linked calendar's access reached first, and what a link to Google keeps per event.

- `calendar_account.identity_digest` (nullable): the keyed digest (HMAC-SHA-256 under
  a key derived from `HERD_SECRET_KEY`, 32 bytes, `ck_calendar_account_identity_digest`)
  of the provider's id of the account, never the id or address itself; a new consent
  with another account is refused (`sync/identity.py`). `identity_key` (nullable, 8
  bytes, `ck_calendar_account_identity_key`): the fingerprint of the key the digest was
  made under, so one under an unknown key is learned anew (review R14-8).
- `calendar_event_link.lossy`, `partial`, `withdrawn` (not null, default false): the
  last read left something out (R14-3), a send that did not finish (R14-1), a remote
  object deleted because the event is cancelled here (R14-2).
- `calendar_link.state` admits `gone` (R14-10): replacing its check drops the one an
  earlier revision made and creates the wider one in the same transaction
  (`contract_of`, so `check_migrations` lets the drop pass); every row valid before
  stays valid.

This migration only widens and adds columns with defaults; the previous release
(1.0.0) knows no calendar accounts or links.

Revision ID: a7c3e9f1b5d4
Revises: f4b8d2e6a1c9
Create Date: 2027-02-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7c3e9f1b5d4"
down_revision: str | None = "f4b8d2e6a1c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

_FLAGS = ("lossy", "partial", "withdrawn")


def _link_states(states: str) -> None:
    op.drop_constraint(op.f("ck_calendar_link_state"), "calendar_link", type_="check")
    op.create_check_constraint(op.f("ck_calendar_link_state"), "calendar_link", states)


def upgrade() -> None:
    op.add_column("calendar_account", sa.Column("identity_digest", sa.LargeBinary(), nullable=True))
    op.create_check_constraint(
        op.f("ck_calendar_account_identity_digest"),
        "calendar_account",
        "identity_digest IS NULL OR octet_length(identity_digest) = 32",
    )
    op.add_column("calendar_account", sa.Column("identity_key", sa.LargeBinary(), nullable=True))
    op.create_check_constraint(
        op.f("ck_calendar_account_identity_key"),
        "calendar_account",
        "identity_key IS NULL OR octet_length(identity_key) = 8",
    )
    for flag in _FLAGS:
        op.add_column(
            "calendar_event_link",
            sa.Column(flag, sa.Boolean(), nullable=False, server_default=sa.text("false")),
        )
    _link_states("state IN ('ok', 'too_large', 'gone')")


def downgrade() -> None:
    op.execute("UPDATE calendar_link SET state = 'too_large' WHERE state = 'gone'")
    _link_states("state IN ('ok', 'too_large')")
    for flag in reversed(_FLAGS):
        op.drop_column("calendar_event_link", flag)
    op.drop_constraint(op.f("ck_calendar_account_identity_key"), "calendar_account", type_="check")
    op.drop_column("calendar_account", "identity_key")
    op.drop_constraint(
        op.f("ck_calendar_account_identity_digest"), "calendar_account", type_="check"
    )
    op.drop_column("calendar_account", "identity_digest")
