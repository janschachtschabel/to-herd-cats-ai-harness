"""What a chat's run asked an AI member and waits for, and what stood behind the question
(`toolbox/asking_agents.py`)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped


class RunAsk(OrgScoped, Base):
    """One question under way: the asking run's call (`run_id`, `step`, `call_id`) and
    the run it began (`asked_run_id`; NULL once that run is gone). It exists only while
    the call waits: whoever reads the answer deletes it."""

    __tablename__ = "run_ask"
    __table_args__ = (Index("ix_run_ask_asked_run_id", "asked_run_id"),)

    run_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("run.id", ondelete="CASCADE"), primary_key=True
    )
    step: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    asked_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("run.id", ondelete="SET NULL")
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class QuestionReads(OrgScoped, Base):
    """What the chat had read when it asked, kept with the question's message (never with
    the asking run, which goes with its chat): every run that is given the question is
    judged by it (`told.py`). `reads`: ids and marks as an event notes them
    (`step_records.reads_content`), never a text; `released`: the person released this
    very question."""

    __tablename__ = "question_reads"

    message_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("message.id", ondelete="CASCADE"), primary_key=True
    )
    reads: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    released: Mapped[bool] = mapped_column(Boolean, nullable=False)
