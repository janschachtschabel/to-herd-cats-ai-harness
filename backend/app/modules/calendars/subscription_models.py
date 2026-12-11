"""Calendar subscriptions (plan M10 decision 11, task 8b): a calendar of kind
`subscription` reads an `.ics` file from an https address, fetched by the worker's own
loop (`worker/calendar_fetch.py`).

- `url_ref`: the address as `enc:` under `HERD_SECRET_KEY` (such addresses often carry
  a secret; rotated by `scripts/rotate_secrets.py`); `host` is what the interface shows.
- `etag`: the last answer's ETag, sent as `If-None-Match` (304: nothing is read).
- `body_sha256`: the SHA-256 of the last body written whole (module review M10a,
  B-6): an answer with the same body is `unchanged`, neither parsed nor written. Kept
  like the ETag: none after a partial write, gone with a new address or zone.
- `next_fetch_at`: when it is due; `leased_until`: a worker holds it until then
  (`lease_repository.claim`, `SKIP LOCKED`), so two never fetch it at once.
- `failures`: failed fetches in a row (backed off from the `Clock`); at
  `MAX_FAILURES` it is paused (`paused_at`) and the space's moderators are told;
  `last_code`: the last failure's code (`subscription.*`, `calendar.*`), never text of
  an answer; `fetched_at`: the last fetch that worked (a 304 too).
- `answered_empty`: the last answer was a calendar without events. A first empty
  answer changes nothing; only a second one in a row empties the calendar
  (`subscription_import.mirror`), so a server's empty error page never wipes it.
- One per calendar; it goes with its calendar (cascade), `version` guards changes.
"""

import uuid
from datetime import datetime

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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk
from app.modules.calendars.models import Calendar

MAX_FAILURES = 5
HOST_MAX = 255
ETAG_MAX = 256
CODE_MAX = 64
DIGEST_BYTES = 32  # SHA-256


class CalendarSubscription(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_subscription"
    __table_args__ = (
        UniqueConstraint("calendar_id"),
        ForeignKeyConstraint(
            ["calendar_id", "space_id"],
            ["calendar.id", "calendar.space_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("failures >= 0", name="failures"),
        CheckConstraint(f"octet_length(body_sha256) = {DIGEST_BYTES}", name="body_sha256"),
        Index("ix_calendar_subscription_space_id", "space_id", "id"),
        Index(
            "ix_calendar_subscription_due",
            "next_fetch_at",
            postgresql_where=text("paused_at IS NULL"),
        ),
    )

    calendar_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    url_ref: Mapped[str] = mapped_column(String, nullable=False)
    host: Mapped[str] = mapped_column(String(HOST_MAX), nullable=False)
    etag: Mapped[str | None] = mapped_column(String(ETAG_MAX))
    body_sha256: Mapped[bytes | None] = mapped_column(LargeBinary)
    next_fetch_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failures: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    last_code: Mapped[str | None] = mapped_column(String(CODE_MAX))
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    answered_empty: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        """Due to be fetched (`lease_repository.claim`): not paused, its time come, its
        calendar not archived."""
        live = exists().where(Calendar.id == cls.calendar_id, Calendar.archived_at.is_(None))
        return cls.paused_at.is_(None) & (cls.next_fetch_at <= now) & live

    @classmethod
    def due_order(cls) -> ColumnElement[datetime]:
        return cls.next_fetch_at.expression
