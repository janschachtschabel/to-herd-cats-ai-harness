"""The semantic index (plan M5 rest decisions 15, 16, task 11).

- `EmbeddingIndex`: one row per organisation and generation: the model that builds it
  (`model`, `model.NAME`), `state` `building|ready|retired`, progress (`jobs_total`,
  `jobs_done`), `ready_at`. At most one building and one ready per organisation (a
  partial unique index); a new generation builds beside the ready one and replaces it
  in one short transaction (`indexer.settle`), which leaves the old one `retired`:
  read by nobody, given no job, and removed in batches (`indexer.sweep`).
- `SearchChunk`: a chunk and its vector only (`source_type` page|ticket|file,
  `source_id`, `source_version`, `ordinal`, `text` ≤ 2,000, `embedding`).
  `source_version` is the version of the source's *text* when indexed:
  `page.text_version`, `work_item.text_version` (raised by the database only when the
  title or the text changes) and a file's `attachment_conversion.version`; a search
  counts a chunk only at the current one (plan decision 18). Never compare it with
  `page.version` or `work_item.version`, which rise with every write. Space, rights,
  draft, trash, tags and lock come from the source by join at query time, never as a
  copy. The one HNSW index spans every organisation and generation: a filtered query
  gets at most `hnsw.ef_search` (40) neighbours before its filter, half of them of the
  building generation during a rebuild, so the search must raise it or scan
  iteratively (pgvector 0.8; task 12).
- `IndexJob`: a source to (re)index for one generation, unique per generation and
  source while open, leased (`leased_until`, `version`, served by
  `calendars/lease_repository.claim`), `attempts` (counted when
  the job is claimed, so one that takes the worker down counts too, audit AU1-5, and given
  back where nothing failed: the text changed, a row was busy, the worker stops in good
  order; after `MAX_ATTEMPTS` a building generation gives the source up, its job kept
  and counted, while one in use tries hourly, up to `TRIES_IN_USE`; review MC5-1). A
  change of a source given up begins its attempts anew (migration
  `m5_index_new_try`). `queued_at` is the first change not indexed yet
  and `due_at` when to work it: a changed text rests for a minute, at most 10 minutes
  after `queued_at` (released because the text changed again, a minute from then,
  whatever is typed meanwhile); a job with `due_at` not after `queued_at` is urgent (a lock, a
  move, a policy, a new generation) and no later change of the text puts it off. Made
  by the database's triggers (migration `m5_search_chunks`): content changes write no
  outbox event (`wiki/events.py`), so a trigger is the one place that sees every write.
  Both times come from the database's clock, the claim's from the worker's.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    ColumnElement,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UnaryExpression,
    UniqueConstraint,
    and_,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow
from app.modules.search import model
from app.modules.search.vector_type import Vector

MAX_CHUNK_CHARS = 2_000
MAX_ATTEMPTS = 3  # `herd_index_enqueue` names it too
TRIES_IN_USE = 24


class IndexState(StrEnum):
    BUILDING = "building"
    READY = "ready"
    RETIRED = "retired"


class SourceType(StrEnum):
    PAGE = "page"
    TICKET = "ticket"
    FILE = "file"


class EmbeddingIndex(UuidPk, OrgScoped, Base):
    __tablename__ = "embedding_index"
    __table_args__ = (
        CheckConstraint("state IN ('building', 'ready', 'retired')", name="state"),
        CheckConstraint("jobs_done >= 0 AND jobs_total >= 0", name="counts"),
        UniqueConstraint("org_id", "generation"),
        Index(
            "uq_embedding_index_one_per_state",
            "org_id",
            "state",
            unique=True,
            postgresql_where=text("state <> 'retired'"),
        ),
    )

    generation: Mapped[int] = mapped_column(Integer, nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    state: Mapped[IndexState] = mapped_column(String(16), nullable=False)
    jobs_total: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    jobs_done: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SearchChunk(UuidPk, OrgScoped, Base):
    __tablename__ = "search_chunk"
    __table_args__ = (
        CheckConstraint("source_type IN ('page', 'ticket', 'file')", name="source_type"),
        CheckConstraint(f"char_length(text) <= {MAX_CHUNK_CHARS}", name="text"),
        CheckConstraint("ordinal >= 0", name="ordinal"),
        UniqueConstraint("index_id", "source_type", "source_id", "ordinal"),
        Index(
            "ix_search_chunk_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "herd_vector.vector_cosine_ops"},
        ),
    )

    index_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("embedding_index.id", ondelete="CASCADE"), nullable=False
    )
    source_type: Mapped[SourceType] = mapped_column(String(16), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    source_version: Mapped[int] = mapped_column(Integer, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(String(MAX_CHUNK_CHARS), nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(model.DIMENSION), nullable=False)


class IndexJob(UuidPk, OrgScoped, Base):
    __tablename__ = "index_job"
    __table_args__ = (
        CheckConstraint("source_type IN ('page', 'ticket', 'file')", name="source_type"),
        CheckConstraint("attempts >= 0", name="attempts"),
        UniqueConstraint("index_id", "source_type", "source_id"),
        Index("ix_index_job_due", "due_at"),
    )

    index_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("embedding_index.id", ondelete="CASCADE"), nullable=False
    )
    source_type: Mapped[SourceType] = mapped_column(String(16), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    queued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
    due_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
    leased_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)

    @classmethod
    def due(cls, now: datetime) -> ColumnElement[bool]:
        return and_(cls.due_at <= now)

    @classmethod
    def urgent(cls) -> ColumnElement[bool]:
        """Due from the moment it was queued: no text at rest."""
        return and_(cls.due_at <= cls.queued_at)

    @classmethod
    def given_up(cls) -> ColumnElement[bool]:
        """Failed `MAX_ATTEMPTS` times: worked no more in a generation being built. One
        still leased is at its last attempt, or its worker died in it."""
        return and_(cls.attempts >= MAX_ATTEMPTS, cls.leased_until.is_(None))

    @classmethod
    def due_order(cls) -> tuple[UnaryExpression[datetime], UnaryExpression[uuid.UUID]]:
        return cls.due_at.asc(), cls.id.asc()
