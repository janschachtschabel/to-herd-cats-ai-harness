"""Linked calendars (plan M10 decisions 12 to 14, task 13b): a person's access to a
calendar provider and the calendars and events mirrored through it.

- `CalendarAccount`: a person's access (`connector_id`, a connector of purpose
  `calendar`, held by the composite foreign key) at a provider (`google`, `caldav`).
  `origins` are the origins she confirmed (decision 18, I14): the provider sends her
  access only there. `state`: `active` and `failing` are synced (`due`), `failing`
  after `MAX_FAILURES` failures in a row (backed off), `needs_reconnect` when the
  provider refused the access, `paused` by the switch or her deactivation (task 13c).
  `next_sync_at`, `not_before` (the earliest a provider's wait or a failure's
  backoff lets it be asked again: a change here never brings `next_sync_at` before
  it, review R13b-4), `leased_until` (`lease_repository.claim`), `failures`,
  `last_code` (a code, never text of an answer), `version`. `identity_digest`: the
  keyed digest of the account the access reached in its first round (task 14,
  `identity.py`; never the id or address), so a new consent with another account is
  refused; `identity_key` the short fingerprint of the key it was made under (review
  R14-8: a digest under a key neither current nor previous is learned anew).
  `copy_link_id`: the link (a `two_way` one of this account) her mirror copies go to
  (task 16, decision 15, `copies.py`); None: none.
- `CalendarLink`: one remote calendar mirrored into one calendar of kind `external`
  in her personal space (1:1). `mode`: `two_way`, `read_only` or `busy_only` (only
  times are stored); `sync_token` the provider's incremental token, stored with the
  last page of a read; `sync_page` the next page of a read a round left (a round reads
  at most `pull.PAGES_PER_ROUND` pages, review R13b-2; the next goes on there);
  `full_reads` counts the full reads begun (the one running is the last); `state` `ok`,
  `too_large` (over `MAX_LINK_EVENTS`) or `gone` (the provider no longer has the remote
  calendar, review R14-10): the calendar stays as it is and is no longer read.
- `CalendarEventLink`: one event (a series with its overrides) and its remote
  object: `remote_id` (made before it is first sent, `remote_id_for`, so a second
  attempt meets the same id), `generation` (a new id once the provider refuses the
  old one for good, I13), `etag` and `content_hash` of the state last reconciled
  (`canonical.content_hash`), `met_in_read` (the last full read that met it: one
  the full read did not meet is gone remotely, also across rounds),
  `organiser_is_self` (I12: an event organised elsewhere is read-only here but for
  her answer, reminders and `busy`), `lossy` (the last read left something out,
  review R14-3: read-only here likewise), `partial` (a send began and did not finish,
  or left an occurrence: the remote object holds part of our own write, so the next
  read takes its ETag and sends the local state again, never a conflict, review
  R14-1), `withdrawn` (the remote object was deleted because the event is cancelled
  here: its tombstone is no deletion of the event, review R14-2; for a copy also one
  its person deleted there, task 16), `copy` (task 16, I17: it stands for a copy of an
  event of another calendar, `copies.py`; never an event of the mirrored calendar),
  `state`
  (`pending`: made here, not yet confirmed by the provider; `synced`; `dirty`: changed
  here since, to be judged by its hash) and `version` (rises with every mark, so a
  push that read an older state leaves it `dirty`).
- `CalendarSyncConflict`: the local version that lost against a remote change
  (decision 14), kept read-only for its person for 30 days (`core/retention.py`).
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ColumnElement,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    exists,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow
from app.core.principal import SystemRole
from app.modules.calendars.models import CalendarSetting
from app.modules.users.models import User

MAX_FAILURES = 5
MAX_LINK_EVENTS = 20_000
REMOTE_ID_MAX = 1024
ETAG_MAX = 256
CODE_MAX = 64
TOKEN_MAX = 4096
DIGEST_BYTES = 32  # SHA-256
KEY_PRINT_BYTES = 8  # `identity.key_print`


class Provider(StrEnum):
    GOOGLE = "google"
    CALDAV = "caldav"


class AccountState(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"
    FAILING = "failing"
    PAUSED = "paused"


class LinkMode(StrEnum):
    TWO_WAY = "two_way"
    READ_ONLY = "read_only"
    BUSY_ONLY = "busy_only"


class LinkStatus(StrEnum):
    OK = "ok"
    TOO_LARGE = "too_large"
    GONE = "gone"


class EventLinkState(StrEnum):
    PENDING = "pending"
    SYNCED = "synced"
    DIRTY = "dirty"


def _in(column: str, values: type[StrEnum]) -> str:
    return f"{column} IN ({', '.join(repr(v.value) for v in values)})"


def _flag(*, on: bool = False) -> Mapped[bool]:
    return mapped_column(Boolean, nullable=False, default=on, server_default=text(str(on).lower()))


class CalendarAccount(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_account"
    __table_args__ = (
        CheckConstraint(_in("provider", Provider), name="provider"),
        CheckConstraint(_in("state", AccountState), name="state"),
        CheckConstraint("purpose = 'calendar'", name="purpose"),
        CheckConstraint("failures >= 0", name="failures"),
        CheckConstraint(
            f"identity_digest IS NULL OR octet_length(identity_digest) = {DIGEST_BYTES}",
            name="identity_digest",
        ),
        CheckConstraint(
            f"identity_key IS NULL OR octet_length(identity_key) = {KEY_PRINT_BYTES}",
            name="identity_key",
        ),
        ForeignKeyConstraint(
            ["connector_id", "purpose"],
            ["connector.id", "connector.purpose"],
            name="fk_calendar_account_connector_purpose",
            ondelete="CASCADE",
        ),
        Index("ix_calendar_account_user_id", "user_id"),
        Index("ix_calendar_account_connector_id", "connector_id"),
        Index(
            "ix_calendar_account_copy_link_id",
            "copy_link_id",
            postgresql_where=text("copy_link_id IS NOT NULL"),
        ),
        Index(
            "ix_calendar_account_due",
            "next_sync_at",
            postgresql_where=text("state IN ('active', 'failing')"),
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[Provider] = mapped_column(String(16), nullable=False)
    connector_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    # The target of the composite foreign key: only a calendar connector serves here.
    purpose: Mapped[str] = mapped_column(
        String(16), nullable=False, default="calendar", server_default="calendar"
    )
    origins: Mapped[list[str]] = mapped_column(
        ARRAY(String(REMOTE_ID_MAX)), nullable=False, default=list, server_default="{}"
    )
    state: Mapped[AccountState] = mapped_column(
        String(16), nullable=False, default=AccountState.ACTIVE, server_default="active"
    )
    next_sync_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    not_before: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failures: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    last_code: Mapped[str | None] = mapped_column(String(CODE_MAX))
    identity_digest: Mapped[bytes | None] = mapped_column(LargeBinary)
    identity_key: Mapped[bytes | None] = mapped_column(LargeBinary)
    # The two tables refer to each other: the key is made after both (`use_alter`).
    copy_link_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_link.id", ondelete="SET NULL", use_alter=True),
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        """Due to be synced (`lease_repository.claim`, I15): active or failing, its time
        come, its person active and no guest, the organisation's switch on."""
        person = exists().where(
            User.id == cls.user_id,
            User.is_active.is_(True),
            User.system_role != SystemRole.GUEST,
        )
        switch = exists().where(
            CalendarSetting.org_id == cls.org_id, CalendarSetting.sync_enabled.is_(True)
        )
        synced = cls.state.in_((AccountState.ACTIVE, AccountState.FAILING))
        return synced & (cls.next_sync_at <= now) & person & switch

    @classmethod
    def due_order(cls) -> ColumnElement[datetime]:
        return cls.next_sync_at.expression


class CalendarLink(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_link"
    __table_args__ = (
        CheckConstraint(_in("mode", LinkMode), name="mode"),
        CheckConstraint(_in("state", LinkStatus), name="state"),
        UniqueConstraint("calendar_id"),
        UniqueConstraint("account_id", "remote_id"),
        ForeignKeyConstraint(
            ["calendar_id", "space_id"],
            ["calendar.id", "calendar.space_id"],
            ondelete="CASCADE",
        ),
        Index("ix_calendar_link_space_id", "space_id"),
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    calendar_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    remote_id: Mapped[str] = mapped_column(String(REMOTE_ID_MAX), nullable=False)
    mode: Mapped[LinkMode] = mapped_column(String(16), nullable=False)
    sync_token: Mapped[str | None] = mapped_column(String(TOKEN_MAX))
    sync_page: Mapped[str | None] = mapped_column(String(TOKEN_MAX))
    full_reads: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    state: Mapped[LinkStatus] = mapped_column(
        String(16), nullable=False, default=LinkStatus.OK, server_default="ok"
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class CalendarEventLink(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_event_link"
    __table_args__ = (
        CheckConstraint(_in("state", EventLinkState), name="state"),
        CheckConstraint("generation >= 0", name="generation"),
        CheckConstraint(f"octet_length(content_hash) = {DIGEST_BYTES}", name="content_hash"),
        UniqueConstraint("link_id", "remote_id"),
        UniqueConstraint("link_id", "event_id"),
        Index("ix_calendar_event_link_event_id", "event_id"),
        Index(
            "ix_calendar_event_link_to_push",
            "link_id",
            postgresql_where=text("state <> 'synced'"),
        ),
    )

    link_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar_link.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar_event.id", ondelete="CASCADE"), nullable=False
    )
    remote_id: Mapped[str] = mapped_column(String(REMOTE_ID_MAX), nullable=False)
    generation: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    etag: Mapped[str | None] = mapped_column(String(ETAG_MAX))
    content_hash: Mapped[bytes | None] = mapped_column(LargeBinary)
    met_in_read: Mapped[int | None] = mapped_column(Integer)
    organiser_is_self: Mapped[bool] = _flag(on=True)
    lossy: Mapped[bool] = _flag()
    partial: Mapped[bool] = _flag()
    withdrawn: Mapped[bool] = _flag()
    copy: Mapped[bool] = _flag()
    state: Mapped[EventLinkState] = mapped_column(
        String(16), nullable=False, default=EventLinkState.PENDING, server_default="pending"
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @staticmethod
    def remote_id_for(event_id: uuid.UUID, generation: int) -> str:
        """The remote id an event made here is sent under: its id in hex and the
        generation (characters of base32hex only, as Google's own ids; a CalDAV
        provider names its file after it)."""
        return f"{event_id.hex}{generation}"


class CalendarSyncConflict(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_sync_conflict"
    __table_args__ = (
        Index("ix_calendar_sync_conflict_user_id", "user_id", "created_at"),
        Index("ix_calendar_sync_conflict_account_id", "account_id"),
        Index("ix_calendar_sync_conflict_created_at", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    # The event that lost (none once it is gone: a remote deletion won).
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar_event.id", ondelete="SET NULL")
    )
    remote_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # The local version as it stood (`canonical.kept`): its series and overrides.
    kept: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
