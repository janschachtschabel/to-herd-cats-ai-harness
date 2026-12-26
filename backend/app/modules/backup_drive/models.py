"""Backup copies in Google Drive (plan 2026-12-25-backup-nach-google-drive): one
`backup_drive` row per organisation, made when an owner first connects an account.

- The connection: `connector_id` (purpose `backup`, the organisation's), `state`
  (`needs_reconnect` until the consent, and once Google refuses the access). The row and
  its recovery key stay when the connection goes, so copies made before stay readable.
- The recovery key: `key_ref` (`enc:`), `key_id` (names the key, never reveals it; each
  copy carries it) and `key_saved_at` (when an owner said it is written down).
- `source_id`: which installation this is, in the marks of its copies. A restored one
  gets its own (`restored.py`), so it never clears the running one's.
- The last copy: `archive` (its name), `archive_at` (when that backup was made: anything
  newer is to be copied), `copied_at`, `copied_bytes`.
- What the worker is at: `doing` with `done_bytes` of `total_bytes`. A `fetch` is asked
  for by `fetch_id` (Google's file id) and `fetch_name`; `fetch_key_ref` holds a typed
  recovery key until the fetch ends; `fetch_code` says how the last one failed.
- The worker's lease (`next_at`, `leased_until`, `failures`, `last_code`), as every
  loop's. `version` guards what an owner sets; the worker's figures never raise it.

Never here or in a log: the key itself, a token, the account's address.
"""

import secrets
import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ColumnElement,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    or_,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

LONGEST_WAIT = timedelta(hours=6)  # the worker never sets `next_at` further ahead
KEEP_DEFAULT = 14
KEEP_MAX = 90
MAX_ARCHIVE_CHARS = 120  # as `backup_run.archive`
MAX_CODE_CHARS = 64
MAX_REMOTE_ID_CHARS = 128  # `drive/ids.file_id`


class DriveState(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"


class Doing(StrEnum):
    COPY = "copy"
    FETCH = "fetch"


def new_source() -> str:
    return secrets.token_hex(8)


def _one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    return CheckConstraint(f"{column} IN ({', '.join(repr(v.value) for v in values)})", column)


class BackupDrive(UuidPk, OrgScoped, Base):
    __tablename__ = "backup_drive"
    __table_args__ = (
        UniqueConstraint("org_id", name="uq_backup_drive_org"),
        _one_of("state", DriveState),
        _one_of("doing", Doing),
        CheckConstraint(f"keep BETWEEN 1 AND {KEEP_MAX}", name="keep"),
        CheckConstraint(
            "key_ref LIKE 'enc:%' AND (fetch_key_ref IS NULL OR fetch_key_ref LIKE 'enc:%')",
            name="keys",
        ),
        CheckConstraint(
            "(fetch_id IS NULL) = (fetch_name IS NULL)"
            " AND (fetch_id IS NOT NULL OR fetch_key_ref IS NULL)",
            name="fetch",
        ),
    )

    connector_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("connector.id", ondelete="SET NULL"), index=True
    )
    state: Mapped[DriveState] = mapped_column(
        String(16), nullable=False, default=DriveState.NEEDS_RECONNECT
    )
    folder_id: Mapped[str | None] = mapped_column(String(MAX_REMOTE_ID_CHARS))
    keep: Mapped[int] = mapped_column(Integer, nullable=False, default=KEEP_DEFAULT)
    key_ref: Mapped[str] = mapped_column(Text, nullable=False)
    key_id: Mapped[str] = mapped_column(String(16), nullable=False)
    source_id: Mapped[str] = mapped_column(String(16), nullable=False, default=new_source)
    key_saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archive: Mapped[str | None] = mapped_column(String(MAX_ARCHIVE_CHARS))
    archive_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    copied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    copied_bytes: Mapped[int | None] = mapped_column(BigInteger)
    doing: Mapped[Doing | None] = mapped_column(String(16))
    done_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    total_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    fetch_id: Mapped[str | None] = mapped_column(String(MAX_REMOTE_ID_CHARS))
    fetch_name: Mapped[str | None] = mapped_column(String(MAX_ARCHIVE_CHARS))
    fetch_key_ref: Mapped[str | None] = mapped_column(Text)
    fetch_code: Mapped[str | None] = mapped_column(String(MAX_CODE_CHARS))
    next_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_code: Mapped[str | None] = mapped_column(String(MAX_CODE_CHARS))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        """A copy only while connected; a fetch at once, a copy's backoff aside. A
        `next_at` beyond the longest wait was set while the clock ran ahead: it counts as
        past, else nothing is copied until that day, and nobody is told."""
        return (
            cls.connector_id.is_not(None)
            & (cls.state == DriveState.ACTIVE)
            & or_(
                cls.next_at <= now,
                cls.next_at > now + LONGEST_WAIT,
                cls.fetch_id.is_not(None),
            )
        )

    @classmethod
    def due_order(cls) -> ColumnElement[datetime]:
        return cls.next_at.asc()
