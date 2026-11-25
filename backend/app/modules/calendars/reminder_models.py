"""Reminders (plan M10 decision 8): a person's reminder of an event row, some minutes
before each of its occurrences.

- A row belongs to one event row and one person (`user_id`): at most
  `MAX_PER_PERSON` per person and row, each `minutes` (0 to `MAX_MINUTES`) once. An
  override has rows of its own (a copy of its series' when it is made), the part a
  split makes takes copies along. They go with the event and with the person
  (foreign keys, `ON DELETE CASCADE`).
- `next_at`: when it is next due, `minutes` before the start of the occurrence it is
  due for (`occurs_at`: `next_at + minutes`); NULL while no occurrence is left to
  remind of (or the row is cancelled or a tombstone). The due loop takes rows by it
  (`ix_calendar_event_reminder_due`).
- `reminded_for`: the start of the occurrence it last reminded of (or skipped), so a
  later reckoning (`reminder_schedule.reschedule`) never lands on it again.
- An event's version stays as it is: reminders are not part of the event.
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

MAX_PER_PERSON = 3
MAX_MINUTES = 40_320  # four weeks
DEFAULT_MINUTES = 10  # for the organiser of a new event and whoever accepts


class CalendarEventReminder(UuidPk, OrgScoped, Base):
    __tablename__ = "calendar_event_reminder"
    __table_args__ = (
        CheckConstraint(f"minutes BETWEEN 0 AND {MAX_MINUTES}", name="minutes"),
        Index(
            "uq_calendar_event_reminder_person",
            "event_id",
            "user_id",
            "minutes",
            unique=True,
        ),
        Index(
            "ix_calendar_event_reminder_due",
            "next_at",
            postgresql_where=text("next_at IS NOT NULL"),
        ),
        Index("ix_calendar_event_reminder_user_id", "user_id"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_event.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("app_user.id", ondelete="CASCADE"), nullable=False
    )
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    next_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reminded_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def occurs_at(self) -> datetime | None:
        """The start of the occurrence it is next due for."""
        return None if self.next_at is None else self.next_at + timedelta(minutes=self.minutes)
