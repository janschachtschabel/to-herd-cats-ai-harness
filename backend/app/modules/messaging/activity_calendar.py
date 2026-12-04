"""Notifications about calendar events in the activity view (plan M10 tasks 4 and 6).

`calendars` builds on messaging, so its tables are named here, not imported (as with
proposals and automations). A notification bound to an event (`calendar_event_id`) is
seen while the person attends that event row: organises it or has an attendee row on
it (a tombstone too, which tells her it was deleted), in a calendar that is not
archived. A reminder (`event_reminder`) is seen besides while she belongs to the
event's space (`member_spaces`: the lists' rule, never admin power), as reminders are
set and fired by that rule (`calendars/reminders.py`). Attending means seeing the
event in full (`calendars/sight.py`), so the entry may name its title, times and her
own answer; a member who does not attend sees a private event's times only
(`redacted`, no title); whoever no longer sees it sees nothing of it.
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
    FromClause,
    Select,
    SQLColumnExpression,
    String,
    Uuid,
    and_,
    case,
    column,
    exists,
    false,
    literal,
    not_,
    or_,
    select,
    table,
)

from app.modules.messaging.notification_models import Notification, NotificationReason

EVENT = table(
    "calendar_event",
    column("id", Uuid),
    column("calendar_id", Uuid),
    column("space_id", Uuid),
    column("title", String),
    column("visibility", String),
    column("starts_at", DateTime(timezone=True)),
    column("ends_at", DateTime(timezone=True)),
    column("all_day", Boolean),
    column("status", String),
    column("deleted_at", DateTime(timezone=True)),
    column("organizer_type", String),
    column("organizer_id", Uuid),
)
ATTENDEE = table(
    "calendar_event_attendee",
    column("event_id", Uuid),
    column("principal_type", String),
    column("principal_id", Uuid),
    column("response", String),
)
CALENDAR = table("calendar", column("id", Uuid), column("archived_at", DateTime(timezone=True)))
# The aliases `seen` looks through, made once (one per call is garbage in cycles).
SHOWN = EVENT.alias("seen_calendar_event")
SHOWN_CALENDAR = CALENDAR.alias("seen_calendar")


@dataclass(frozen=True, slots=True)
class EventEntry:
    """What an entry shows of its event: `cancelled` when it was called off or
    deleted; `response` the person's own answer (none: she organises it or is not
    invited); `occurs_at` the occurrence a reminder is about (all-day: its day at
    00:00 UTC); `redacted`: a private
    event she does not attend (no title)."""

    id: uuid.UUID
    title: str | None
    starts_at: datetime
    ends_at: datetime
    all_day: bool
    cancelled: bool
    response: str | None
    occurs_at: datetime | None
    redacted: bool


def _mine(person: uuid.UUID) -> ColumnElement[bool]:
    return and_(ATTENDEE.c.principal_type == "user", ATTENDEE.c.principal_id == person)


def _attends(event: FromClause, person: uuid.UUID) -> ColumnElement[bool]:
    """Whether the person organises the (correlated) event row or is invited to it."""
    invited = (
        select(ATTENDEE.c.event_id)
        .where(ATTENDEE.c.event_id == event.c.id, _mine(person))
        .correlate(event)
        .exists()
    )
    return or_(and_(event.c.organizer_type == "user", event.c.organizer_id == person), invited)


def seen(person: uuid.UUID, member_spaces: Select[uuid.UUID] | None) -> ColumnElement[bool]:
    """Whether the notification's event is one the person attends now, or, for a
    reminder, one in a space of `member_spaces` (her lists' spaces)."""
    shown, calendar = SHOWN, SHOWN_CALENDAR
    member: ColumnElement[bool] = false()
    if member_spaces is not None:
        member = and_(
            Notification.reason == NotificationReason.EVENT_REMINDER,
            shown.c.space_id.in_(member_spaces.correlate(None)),
        )
    found = (
        exists()
        .where(
            shown.c.id == Notification.calendar_event_id,
            calendar.c.id == shown.c.calendar_id,
            calendar.c.archived_at.is_(None),
            or_(_attends(shown, person), member),
        )
        .correlate_except(shown, calendar)
    )
    return and_(Notification.calendar_event_id.is_not(None), found)


def columns(person: uuid.UUID) -> list[SQLColumnExpression[Any]]:
    """The event's columns for the entry (the list joins `EVENT` on the notification),
    the person's own answer last."""
    answer = (
        select(ATTENDEE.c.response)
        .where(ATTENDEE.c.event_id == EVENT.c.id, _mine(person))
        .scalar_subquery()
    )
    cancelled = or_(EVENT.c.status == "cancelled", EVENT.c.deleted_at.is_not(None))
    redacted = and_(EVENT.c.visibility != "default", not_(_attends(EVENT, person)))
    return [
        EVENT.c.id,
        case((redacted, literal(None, String)), else_=EVENT.c.title),
        EVENT.c.starts_at,
        EVENT.c.ends_at,
        EVENT.c.all_day,
        cancelled,
        answer,
        Notification.occurs_at,
        redacted,
    ]


def entry(values: Sequence[object]) -> EventEntry | None:
    """The event of a row's `columns` (none for a notification of another kind)."""
    event_id, title, starts_at, ends_at, all_day, cancelled, response, occurs_at, redacted = values
    if not isinstance(event_id, uuid.UUID):
        return None
    assert isinstance(starts_at, datetime) and isinstance(ends_at, datetime)
    return EventEntry(
        event_id,
        title if isinstance(title, str) else None,
        starts_at,
        ends_at,
        bool(all_day),
        bool(cancelled),
        response if isinstance(response, str) else None,
        occurs_at if isinstance(occurs_at, datetime) else None,
        bool(redacted),
    )
