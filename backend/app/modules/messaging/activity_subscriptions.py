"""Notifications about calendar subscriptions in the activity view (plan M10 task 8b).

`calendars` builds on messaging, so its tables are named here, not imported (as in
`activity_calendar.py`). A `calendar_paused` notification (a subscription failed five
times in a row and was paused) is seen while the person moderates the subscription's
space now (`moderated`: `access.space_ids_with(actor, calendar.moderate)`) and its
calendar is not archived; the entry names the subscription, its calendar and space,
its host and whether it is still paused.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import (
    ColumnElement,
    DateTime,
    Select,
    SQLColumnExpression,
    String,
    Uuid,
    and_,
    column,
    exists,
    false,
    table,
)

from app.modules.messaging.notification_models import Notification

SUBSCRIPTION = table(
    "calendar_subscription",
    column("id", Uuid),
    column("calendar_id", Uuid),
    column("space_id", Uuid),
    column("host", String),
    column("paused_at", DateTime(timezone=True)),
)
CALENDAR = table("calendar", column("id", Uuid), column("archived_at", DateTime(timezone=True)))
# The aliases `seen` looks through, made once.
SHOWN = SUBSCRIPTION.alias("seen_calendar_subscription")
SHOWN_CALENDAR = CALENDAR.alias("seen_subscription_calendar")


@dataclass(frozen=True, slots=True)
class SubscriptionEntry:
    id: uuid.UUID
    calendar_id: uuid.UUID
    space_id: uuid.UUID
    host: str
    paused: bool  # still paused now


def seen(moderated: Select[uuid.UUID] | None) -> ColumnElement[bool]:
    """Whether the notification's subscription lies in a space the person moderates."""
    if moderated is None:
        return false()
    shown, calendar = SHOWN, SHOWN_CALENDAR
    found = (
        exists()
        .where(
            shown.c.id == Notification.calendar_subscription_id,
            calendar.c.id == shown.c.calendar_id,
            calendar.c.archived_at.is_(None),
            shown.c.space_id.in_(moderated.correlate(None)),
        )
        .correlate_except(shown, calendar)
    )
    return and_(Notification.calendar_subscription_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The subscription's columns for the entry (the list joins `SUBSCRIPTION`)."""
    return [
        SUBSCRIPTION.c.id,
        SUBSCRIPTION.c.calendar_id,
        SUBSCRIPTION.c.space_id,
        SUBSCRIPTION.c.host,
        SUBSCRIPTION.c.paused_at.is_not(None),
    ]


def entry(values: Sequence[object]) -> SubscriptionEntry | None:
    subscription_id, calendar_id, space_id, host, paused = values
    if not isinstance(subscription_id, uuid.UUID):
        return None
    assert isinstance(calendar_id, uuid.UUID) and isinstance(space_id, uuid.UUID)
    return SubscriptionEntry(subscription_id, calendar_id, space_id, str(host), bool(paused))
