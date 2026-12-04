"""Event proposals in the activity view (plan M10 task 19).

`calendars` builds on messaging, so its table is named here, not imported (as in
`activity_sync.py`). An `event_proposal` notification (an agent's run proposed an event
to the person who asked it) is seen by the proposal's person alone while the proposal
is open, has not expired and its calendar is not archived (review R19-9: such a one
only waits to expire; the notification goes with the proposal, `ON DELETE CASCADE`);
the entry names the proposal with its title and times (hers alone: she is
the only reader) and the agent as its author.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    ColumnElement,
    DateTime,
    SQLColumnExpression,
    String,
    Uuid,
    and_,
    column,
    exists,
    func,
    table,
)

from app.modules.messaging.notification_models import Notification

PROPOSAL = table(
    "calendar_event_proposal",
    column("id", Uuid),
    column("user_id", Uuid),
    column("agent_id", Uuid),
    column("title", String),
    column("starts_at", DateTime(timezone=True)),
    column("ends_at", DateTime(timezone=True)),
    column("all_day", Boolean),
    column("state", String),
    column("expires_at", DateTime(timezone=True)),
    column("calendar_id", Uuid),
)
SHOWN = PROPOSAL.alias("seen_event_proposal")  # made once
CALENDAR = table("calendar", column("id", Uuid), column("archived_at", DateTime(timezone=True)))
LIVE_CALENDAR = CALENDAR.alias("seen_proposal_calendar")  # made once


@dataclass(frozen=True, slots=True)
class ProposalEntry:
    id: uuid.UUID
    title: str
    starts_at: datetime
    ends_at: datetime
    all_day: bool


def seen(user_id: uuid.UUID) -> ColumnElement[bool]:
    """Whether the notification's proposal is the person's own, open, not expired and
    in a calendar not archived."""
    shown = SHOWN
    found = (
        exists()
        .where(
            shown.c.id == Notification.event_proposal_id,
            shown.c.user_id == user_id,
            shown.c.state == "open",
            shown.c.expires_at > func.now(),
            LIVE_CALENDAR.c.id == shown.c.calendar_id,
            LIVE_CALENDAR.c.archived_at.is_(None),
        )
        .correlate_except(shown, LIVE_CALENDAR)
    )
    return and_(Notification.event_proposal_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The proposal's columns for the entry (the list joins `PROPOSAL`)."""
    return [
        PROPOSAL.c.id,
        PROPOSAL.c.title,
        PROPOSAL.c.starts_at,
        PROPOSAL.c.ends_at,
        PROPOSAL.c.all_day,
    ]


def entry(values: Sequence[object]) -> ProposalEntry | None:
    proposal_id, title, starts_at, ends_at, all_day = values
    if not isinstance(proposal_id, uuid.UUID):
        return None
    assert isinstance(starts_at, datetime) and isinstance(ends_at, datetime)
    return ProposalEntry(proposal_id, str(title), starts_at, ends_at, bool(all_day))
