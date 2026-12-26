"""What a chat's run asked an AI member and waits for (`toolbox/asking_agents.py`)."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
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
