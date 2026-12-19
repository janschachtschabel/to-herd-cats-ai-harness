"""The semantic index (plan M5 rest decisions 15, 16, task 11).

- `EmbeddingIndex`: one row per organisation and generation: the model that builds it
  (`model`, `model.NAME`), `dimension`, `state` `building|ready`, progress
  (`jobs_total`, `jobs_done`), `ready_at`, `version`. At most one of each state per
  organisation (partial unique indexes); a new generation builds beside the ready one
  and replaces it in one transaction (`indexer.finish`).
- `SearchChunk`: a chunk and its vector only (`source_type` page|ticket|file,
  `source_id`, `source_version`: the source's `version` when indexed, a file's that of
  its conversion; `ordinal`, `text` ≤ 2,000, `embedding`). Space, rights, draft,
  trash, tags and lock come from the source by join at query time, never as a copy.
- `IndexJob`: a source to (re)index for one generation, unique per generation and
  source while open, due at `due_at`, leased (`leased_until`, `version`, served by
  `calendars/lease_repository.claim`), `attempts` (failures of the model; the third
  drops the job). Made by the database's triggers (migration `m5_search_chunks`):
  content changes write no outbox event (`wiki/events.py`), so a trigger is the one
  place that sees every write.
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
MAX_ATTEMPTS = 3


class IndexState(StrEnum):
    BUILDING = "building"
    READY = "ready"


class SourceType(StrEnum):
    PAGE = "page"
    TICKET = "ticket"
    FILE = "file"


class EmbeddingIndex(UuidPk, OrgScoped, Base):
    __tablename__ = "embedding_index"
    __table_args__ = (
        CheckConstraint("state IN ('building', 'ready')", name="state"),
        CheckConstraint("jobs_done >= 0 AND jobs_total >= 0", name="counts"),
        UniqueConstraint("org_id", "generation"),
        Index("uq_embedding_index_one_per_state", "org_id", "state", unique=True),
    )

    generation: Mapped[int] = mapped_column(Integer, nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[IndexState] = mapped_column(String(16), nullable=False)
    jobs_total: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    jobs_done: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)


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
    def due_order(cls) -> tuple[UnaryExpression[datetime], UnaryExpression[uuid.UUID]]:
        return cls.due_at.asc(), cls.id.asc()
