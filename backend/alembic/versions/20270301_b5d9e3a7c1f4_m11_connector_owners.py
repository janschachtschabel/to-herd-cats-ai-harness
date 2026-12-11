"""m11 connector owners (plan M11 task 1, decisions 5 and 6): connectors and OAuth apps
of the purposes `drive` and `mail`, a connector owned by a space, a password connector
for mail, and the organisation's integration switches.

- `connector.space_id` (nullable, cascading with the space, indexed): the space of a
  connector of scope `space`. The checks `scope` (adds `space`), `auth_kind` (adds
  `password`), `purpose` (adds `drive`, `mail`), `owner` (`personal` with `owner_id`,
  now also `space` with `space_id`) and `purpose_personal` (a non-MCP connector is
  personal or a space's) are replaced; `space_purpose` (scope `space` only for `drive`
  and `mail`) and `password_purpose` (`password` only for `mail`) are new. `secret_ref`
  stays as it is: a space's connector, like a personal one, holds `enc:` only.
- `oauth_client.purpose` adds `drive` and `mail`.
- `integration_setting`: one row per organisation, `drive_enabled` and `mail_enabled`
  (both off), `version`.

This migration only widens: each replaced check admits every row the one before
admitted (the new column is NULL on every existing row), so the drops pass
`check_migrations` with `contract_of`. The previous release (1.0.0) never writes the
new values or column, but it reads them (review M11 R1-1, documented, not prevented):
it lists shared connectors by `owner_id IS NULL`, which a space connector meets, and a
person's by `owner_id` alone, which her mailbox password meets; its answer schema
knows no scope `space` and no kind `password`, so its shared list (the AI
administration's) answers 500 while any space connector exists, and her personal list
500 while she holds a password one. By id it lets an `ai.manage` holder delete a
space's connector or start its OAuth flow. Nothing leaks and nothing is sent: an MCP
server names only an `mcp` connector (the foreign key of M10, R13a-8). Hence the
operators' rules (`docs/RELEASE-NEXT.md`, `docs/MCP.md`): switch Drive and mail on
only after every API process runs this code; before running 1.0.0 code again, switch
both off and disconnect every space and password access, or migrate below this
revision (the downgrade deletes the rows).

Downgrade: below this revision a drive or mail row would break the narrower checks
(and, below M10's purpose migration, count as MCP), so the downgrade deletes them
first, connectors (their secrets and tokens are in the row; their OAuth flows go by
cascade) before apps; the M11 tables that reference them are dropped by later
revisions' downgrades before this one runs.

Revision ID: b5d9e3a7c1f4
Revises: d6e1a3f7b9c2
Create Date: 2027-03-01 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b5d9e3a7c1f4"
down_revision: str | None = "d6e1a3f7b9c2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "9e4b6d2f8a17"

_NEW = {
    "scope": "scope IN ('shared', 'personal', 'space')",
    "auth_kind": "auth_kind IN ('bearer', 'header', 'oauth', 'password')",
    "purpose": "purpose IN ('mcp', 'calendar', 'drive', 'mail')",
    "owner": (
        "(scope = 'personal') = (owner_id IS NOT NULL)"
        " AND (scope = 'space') = (space_id IS NOT NULL)"
    ),
    "purpose_personal": (
        "purpose = 'mcp' OR (scope IN ('personal', 'space') AND mcp_server_id IS NULL)"
    ),
}
_OLD = {
    "scope": "scope IN ('shared', 'personal')",
    "auth_kind": "auth_kind IN ('bearer', 'header', 'oauth')",
    "purpose": "purpose IN ('mcp', 'calendar')",
    "owner": "(scope = 'personal') = (owner_id IS NOT NULL)",
    "purpose_personal": "purpose = 'mcp' OR (scope = 'personal' AND mcp_server_id IS NULL)",
}
_ADDED = {
    "space_purpose": "scope <> 'space' OR purpose IN ('drive', 'mail')",
    "password_purpose": "auth_kind <> 'password' OR purpose = 'mail'",
}


def _replace(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
    op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, condition)


def upgrade() -> None:
    op.add_column("connector", sa.Column("space_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_connector_space_id_space"),
        "connector",
        "space",
        ["space_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(op.f("ix_connector_space_id"), "connector", ["space_id"])
    for name, condition in _NEW.items():
        _replace("connector", name, condition)
    for name, condition in _ADDED.items():
        op.create_check_constraint(op.f(f"ck_connector_{name}"), "connector", condition)
    _replace("oauth_client", "purpose", _NEW["purpose"])
    op.create_table(
        "integration_setting",
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("drive_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("mail_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["org_id"],
            ["organization.id"],
            name=op.f("fk_integration_setting_org_id_organization"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("org_id", name=op.f("pk_integration_setting")),
    )


def downgrade() -> None:
    op.drop_table("integration_setting")
    op.execute("DELETE FROM connector WHERE purpose IN ('drive', 'mail')")
    op.execute("DELETE FROM oauth_client WHERE purpose IN ('drive', 'mail')")
    _replace("oauth_client", "purpose", _OLD["purpose"])
    for name in _ADDED:
        op.drop_constraint(op.f(f"ck_connector_{name}"), "connector", type_="check")
    for name, condition in _OLD.items():
        _replace("connector", name, condition)
    op.drop_index(op.f("ix_connector_space_id"), table_name="connector")
    op.drop_constraint(op.f("fk_connector_space_id_space"), "connector", type_="foreignkey")
    op.drop_column("connector", "space_id")
