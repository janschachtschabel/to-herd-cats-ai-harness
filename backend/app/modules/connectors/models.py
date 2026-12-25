"""Connectors (plan M8 decision 9): stored credentials for external servers.

- `scope`: `shared` belongs to the organisation (managed with `ai.manage`); `personal`
  belongs to `owner_id` alone (managed by that person, with `ai.use`).
- `auth_kind`: `bearer` sends `Authorization: Bearer <secret>`; `header` sends the
  secret as the value of `header_name`; `oauth` (task 8) sends the access token it
  got from the authorization server of its `oauth_client_id` as a bearer token.
- `secret_ref` is a reference (`core/secrets.py`), never the secret: `enc:` or, for a
  shared connector, `env:HERD_AI_*`; a personal one is `enc:` only (a person cannot
  name the server's environment). For `oauth` it is the access token, `enc:` only,
  and NULL while the connector is not connected; `refresh_token_ref` (`enc:`) and
  `token_expires_at` come with it and go with it.
- `mcp_server_id` (personal only, task 6): the external MCP server a personal
  connector serves, at most one per person and server; it goes with the server.
- `purpose` (plan M10 decision 18): `mcp` (every connector of M8) or `calendar` (a
  person's access to her external calendar). The M8 services see `mcp` alone; what a
  purpose needs is `connectors/purposes.py`. A `calendar` connector is personal, serves
  no MCP server and names only an OAuth client of its own purpose (the composite
  foreign key holds that in the database, too).
- `drive`, `mail` (plan M11 decision 6): a Google Drive or a mailbox access, personal
  (`owner_id`) or of a space (`scope` `space`, `space_id` set, `owner_id` empty: only
  these two purposes; a space's connection is used by the space's rights, decision 3).
  A `mail` access may be a `password` (an IMAP/SMTP account's password, `enc:` in
  `secret_ref`; user name, hosts and ports live with the mailbox): its plaintext comes
  only from `credentials.password_for`, never as a header. A space connector is in no
  list of shared ones (`scope = 'shared'` alone names those).
- `backup`: the Google Drive the organisation's backups are copied to
  (`modules/backup_drive`), OAuth only and always `shared`: it is the organisation's,
  never a person's or a space's.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, Timestamps, UuidPk

MAX_NAME_CHARS = 120
MAX_HEADER_CHARS = 100


class Purpose(StrEnum):
    """What a connector or an OAuth client is for (`connectors/purposes.py`)."""

    MCP = "mcp"
    CALENDAR = "calendar"
    DRIVE = "drive"
    MAIL = "mail"
    BACKUP = "backup"


class ConnectorScope(StrEnum):
    SHARED = "shared"
    PERSONAL = "personal"
    SPACE = "space"


class AuthKind(StrEnum):
    BEARER = "bearer"
    HEADER = "header"
    OAUTH = "oauth"
    PASSWORD = "password"  # noqa: S105 (the name of a kind, no secret)


# The purposes whose connectors a space may own (decision 6).
SPACE_PURPOSES = (Purpose.DRIVE, Purpose.MAIL)


def _in(column: str, values: type[StrEnum]) -> str:
    return f"{column} IN ({', '.join(repr(v.value) for v in values)})"


class Connector(UuidPk, OrgScoped, Timestamps, Base):
    __tablename__ = "connector"
    __table_args__ = (
        CheckConstraint(_in("scope", ConnectorScope), name="scope"),
        CheckConstraint(_in("auth_kind", AuthKind), name="auth_kind"),
        CheckConstraint(
            "(scope = 'personal') = (owner_id IS NOT NULL)"
            " AND (scope = 'space') = (space_id IS NOT NULL)",
            name="owner",
        ),
        CheckConstraint("(auth_kind = 'header') = (header_name IS NOT NULL)", name="header_name"),
        CheckConstraint(
            "secret_ref LIKE 'enc:%' OR (scope = 'shared' AND secret_ref LIKE 'env:%')",
            name="secret_ref",
        ),
        CheckConstraint("(auth_kind = 'oauth') = (oauth_client_id IS NOT NULL)", name="oauth"),
        CheckConstraint("auth_kind = 'oauth' OR secret_ref IS NOT NULL", name="secret_set"),
        CheckConstraint(
            "auth_kind <> 'oauth' OR secret_ref IS NULL OR secret_ref LIKE 'enc:%'",
            name="oauth_secret",
        ),
        CheckConstraint(
            "refresh_token_ref IS NULL OR (secret_ref IS NOT NULL"
            " AND refresh_token_ref LIKE 'enc:%')",
            name="refresh_token",
        ),
        CheckConstraint("auth_kind = 'oauth' OR token_expires_at IS NULL", name="token_expires"),
        # One name per owner (the service also compares case-insensitively).
        Index(
            "uq_connector_shared_name",
            "org_id",
            "name",
            unique=True,
            postgresql_where=text("owner_id IS NULL"),
        ),
        Index(
            "uq_connector_personal_name",
            "owner_id",
            "name",
            unique=True,
            postgresql_where=text("owner_id IS NOT NULL"),
        ),
        CheckConstraint("mcp_server_id IS NULL OR scope = 'personal'", name="server"),
        Index(
            "uq_connector_server_owner",
            "mcp_server_id",
            "owner_id",
            unique=True,
            postgresql_where=text("mcp_server_id IS NOT NULL"),
        ),
        CheckConstraint(_in("purpose", Purpose), name="purpose"),
        # The target of `mcp_server`'s (connector_id, purpose) foreign key (R13a-8).
        UniqueConstraint("id", "purpose"),
        CheckConstraint(
            "purpose = 'mcp' OR (mcp_server_id IS NULL"
            " AND (scope = 'shared') = (purpose = 'backup'))",
            name="purpose_personal",
        ),
        CheckConstraint("scope <> 'space' OR purpose IN ('drive', 'mail')", name="space_purpose"),
        CheckConstraint("auth_kind <> 'password' OR purpose = 'mail'", name="password_purpose"),
        CheckConstraint("purpose <> 'backup' OR auth_kind = 'oauth'", name="backup_oauth"),
        # An OAuth connector connects through an app of its own purpose.
        ForeignKeyConstraint(
            ["oauth_client_id", "purpose"],
            ["oauth_client.id", "oauth_client.purpose"],
            name="fk_connector_oauth_client_purpose",
            ondelete="RESTRICT",
        ),
    )

    scope: Mapped[ConnectorScope] = mapped_column(String(16), nullable=False)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE")
    )
    # `space` only: the team or open space the connector belongs to (plan M11).
    space_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(MAX_NAME_CHARS), nullable=False)
    auth_kind: Mapped[AuthKind] = mapped_column(String(16), nullable=False)
    header_name: Mapped[str | None] = mapped_column(String(MAX_HEADER_CHARS))
    secret_ref: Mapped[str | None] = mapped_column(Text)
    oauth_client_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("oauth_client.id", ondelete="RESTRICT"), index=True
    )
    refresh_token_ref: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mcp_server_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mcp_server.id", ondelete="CASCADE", use_alter=True),
    )
    purpose: Mapped[Purpose] = mapped_column(
        String(16), nullable=False, default=Purpose.MCP, server_default=Purpose.MCP.value
    )
    # Bumped by every write; a write names the version it read (409).
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
