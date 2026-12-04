"""Event proposals (plan M10 decision 20, task 19): an event an agent's run proposes to
the person who asked, decided by her alone.

- A proposal names its person (`user_id`, the run's asker), the agent and the run
  (`run_id`, no foreign key, like `page_proposal.run_id`: it outlives its run), the
  calendar the event would go into and the event as the run checked it (its times as
  `event_times.check` stored them: an all-day one on 00:00 UTC of its first day and of
  the day after its last, without a zone), with the people and agents to invite
  (`attendees`, `[{"type": "user"|"agent", "id": …}]`, never an address).
- `copy_out`: what the run had read allowed a linked calendar (`DataLocation.EXTERNAL`,
  I18) when it proposed; the event made on accepting keeps it (`proposals.py`).
- `state`: `open` until she accepts (the event is made as hers, `event_id`) or rejects
  it, each at the `version` read (409 otherwise); an open one past `expires_at` (14
  days after it was made) can no longer be accepted and leaves the lists and the
  activity. Rows go 30 days after `expires_at` (`core/retention.py`).
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk, utcnow
from app.modules.calendars.event_models import (
    LOCATION_MAX,
    RRULE_MAX,
    TITLE_MAX,
    TZID_MAX,
    EventVisibility,
)

MAX_PROPOSAL_ATTENDEES = 50


class EventProposalState(StrEnum):
    OPEN = "open"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


def _values(kind: type[StrEnum]) -> str:
    return ", ".join(f"'{v.value}'" for v in kind)


class CalendarEventProposal(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_event_proposal"
    __table_args__ = (
        CheckConstraint(f"state IN ({_values(EventProposalState)})", name="state"),
        CheckConstraint(f"visibility IN ({_values(EventVisibility)})", name="visibility"),
        CheckConstraint("ends_at >= starts_at", name="times"),
        CheckConstraint("all_day = (tzid IS NULL)", name="zone"),
        Index(
            "ix_calendar_event_proposal_open",
            "user_id",
            "id",
            postgresql_where=text("state = 'open'"),
        ),
        Index("ix_calendar_event_proposal_expires_at", "expires_at"),
        Index("ix_calendar_event_proposal_calendar_id", "calendar_id"),
        Index("ix_calendar_event_proposal_agent_id", "agent_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("agent.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    calendar_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(TITLE_MAX), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    location: Mapped[str] = mapped_column(String(LOCATION_MAX), nullable=False, default="")
    all_day: Mapped[bool] = mapped_column(Boolean, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tzid: Mapped[str | None] = mapped_column(String(TZID_MAX))
    rrule: Mapped[str | None] = mapped_column(String(RRULE_MAX))
    visibility: Mapped[EventVisibility] = mapped_column(String(16), nullable=False)
    busy: Mapped[bool] = mapped_column(Boolean, nullable=False)
    attendees: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    copy_out: Mapped[bool] = mapped_column(Boolean, nullable=False)
    state: Mapped[EventProposalState] = mapped_column(
        String(16), nullable=False, default=EventProposalState.OPEN
    )
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("calendar_event.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
