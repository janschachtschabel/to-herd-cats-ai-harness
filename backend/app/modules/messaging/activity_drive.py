"""Notifications about Drive connections in the activity view (plan M11 decision 25).

`drive` builds on messaging, so its table is named here, not imported (as in
`activity_subscriptions.py`). A `drive_reconnect` notification (the connection needs a
new consent) is seen while the person owns the connection or, for a space's, moderates
the space now (`moderated`: `access.space_ids_with(actor, drive.moderate)`); the entry
names the connection, its label, whose it is and its state now, never content.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Select,
    SQLColumnExpression,
    String,
    Uuid,
    and_,
    case,
    column,
    exists,
    or_,
    table,
)

from app.modules.messaging.notification_models import Notification

ACCOUNT = table(
    "drive_account",
    column("id", Uuid),
    column("owner_id", Uuid),
    column("space_id", Uuid),
    column("connector_id", Uuid),
    column("label", String),
    column("state", String),
)
# The alias `seen` looks through, made once.
SHOWN = ACCOUNT.alias("seen_drive_account")


@dataclass(frozen=True, slots=True)
class DriveEntry:
    id: uuid.UUID
    label: str
    space_id: uuid.UUID | None  # None: a person's own
    state: str  # `active`, `needs_reconnect` or `paused`, as it is now


def seen(user_id: uuid.UUID, moderated: Select[uuid.UUID] | None) -> ColumnElement[bool]:
    """Whether the notification's connection is hers or lies in a space she moderates."""
    shown = SHOWN
    hers = shown.c.owner_id == user_id
    whose = (
        hers if moderated is None else or_(hers, shown.c.space_id.in_(moderated.correlate(None)))
    )
    found = (
        exists().where(shown.c.id == Notification.drive_account_id, whose).correlate_except(shown)
    )
    return and_(Notification.drive_account_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The connection's columns for the entry (the list joins `ACCOUNT`)."""
    state = case(
        (ACCOUNT.c.state == "paused", ACCOUNT.c.state),
        (ACCOUNT.c.connector_id.is_(None), "needs_reconnect"),
        else_=ACCOUNT.c.state,
    )
    return [ACCOUNT.c.id, ACCOUNT.c.label, ACCOUNT.c.space_id, state]


def entry(values: Sequence[object]) -> DriveEntry | None:
    account_id, label, space_id, state = values
    if not isinstance(account_id, uuid.UUID):
        return None
    assert space_id is None or isinstance(space_id, uuid.UUID)
    return DriveEntry(account_id, str(label), space_id, str(state))
