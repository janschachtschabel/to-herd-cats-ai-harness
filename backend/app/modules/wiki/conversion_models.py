"""A file's conversion to Markdown (plan M5 rest, decision 4): one row per attachment
whose type converts (`conversion/lanes.CONVERTIBLE`), made
with the attachment (`conversions.ConversionService.enqueue`) or by the due loop's
backfill for older ones, and worked off by the worker's conversion loop
(`worker/conversion.py`).

`lane` is the kind of worker that converts it (`conversion/lanes.py`: `text`, the
ordinary one; `docling`, plan M5 rest task 8), fixed when the row is made.
`state` is `queued` (due at `next_attempt_at`), `done` (`markdown`, `truncated`,
`converted_at`) or `failed` (`error_code`, one of `conversion_outcome.CODES`); the
checks hold Markdown to `done` and a code to `failed`. `attempts` counts the times
a worker began it (`conversion_outcome.begun`; the fifth passing failure, or a sixth
beginning, fails it). `leased_until` and `version` serve
`calendars/lease_repository.claim` (`id` is a synonym of `attachment_id`): a worker
writes only at the lease and version it claimed. `markdown` and `search_tsv` (the
generated full-text column, decision 9, over the text's first `search_chars`
characters: all of them unless the vector would pass PostgreSQL's 1 MiB, review M5
RA3-1) are deferred: never loaded with lists. The row
goes with its attachment (`ON DELETE CASCADE`); rights, lock and deletion are the
attachment's."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ColumnElement,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UnaryExpression,
    and_,
    false,
    text,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, synonym

from app.core.models_base import Base, OrgScoped
from app.modules.conversion.lanes import Lane

MAX_CODE_CHARS = 64
SEARCH_TSV_SQL = (
    "to_tsvector('german'::regconfig, left(coalesce(markdown, ''), search_chars)) || "
    "to_tsvector('simple'::regconfig, left(coalesce(markdown, ''), search_chars))"
)


class ConversionState(StrEnum):
    QUEUED = "queued"
    DONE = "done"
    FAILED = "failed"


class AttachmentConversion(OrgScoped, Base):
    __tablename__ = "attachment_conversion"
    __table_args__ = (
        CheckConstraint("state IN ('queued', 'done', 'failed')", name="state"),
        CheckConstraint("lane IN ('text', 'docling')", name="lane"),
        CheckConstraint("(state = 'done') = (markdown IS NOT NULL)", name="markdown"),
        CheckConstraint("(state = 'failed') = (error_code IS NOT NULL)", name="error_code"),
        CheckConstraint("attempts >= 0", name="attempts"),
        CheckConstraint("search_chars >= 0", name="search_chars"),
        Index(
            "ix_attachment_conversion_due",
            "next_attempt_at",
            postgresql_where=text("state = 'queued'"),
        ),
        Index(
            "ix_attachment_conversion_lane_due",
            "lane",
            "next_attempt_at",
            postgresql_where=text("state = 'queued'"),
        ),
        Index("ix_attachment_conversion_search_tsv", "search_tsv", postgresql_using="gin"),
    )

    attachment_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("attachment.id", ondelete="CASCADE"),
        primary_key=True,
    )
    lane: Mapped[Lane] = mapped_column(
        String(16), default=Lane.TEXT, server_default=Lane.TEXT.value, nullable=False
    )
    state: Mapped[ConversionState] = mapped_column(String(16), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(MAX_CODE_CHARS))
    markdown: Mapped[str | None] = mapped_column(Text, deferred=True)
    # How many of the text's characters `search_tsv` covers (`conversion_outcome.done`).
    search_chars: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    truncated: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    converted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    # Read only by the search's SQL (task 5); deferred, never loaded with a row.
    search_tsv: Mapped[str] = mapped_column(
        TSVECTOR, Computed(SEARCH_TSV_SQL, persisted=True), deferred=True
    )

    id = synonym("attachment_id")  # what `lease_repository.claim` names

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        """Queued and its time come (the claim adds: no lease running)."""
        return and_(cls.state == ConversionState.QUEUED.value, cls.next_attempt_at <= now)

    @classmethod
    def due_order(cls) -> tuple[UnaryExpression[datetime], UnaryExpression[uuid.UUID]]:
        """The longest due first; rows due at one instant (a backfill's batch) by id."""
        return cls.next_attempt_at.asc(), cls.attachment_id.asc()
