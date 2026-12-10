"""Notifications about mailboxes in the activity view (plan M11 decision 25, task 15a).

`mail` builds on messaging, so its table is named here, not imported (as in
`activity_drive.py`). A `mail_paused` notification (the mailbox rests: it waits for a
new password or consent, or the intake paused it after failures) is seen while the
person owns the mailbox or, for a space's, moderates the space now (`moderated`:
`access.space_ids_with(actor, mail.moderate)`); the entry names the mailbox, its label,
whose it is, its state now and its last code, never an address or content.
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

MAILBOX = table(
    "mailbox",
    column("id", Uuid),
    column("owner_id", Uuid),
    column("space_id", Uuid),
    column("connector_id", Uuid),
    column("label", String),
    column("state", String),
    column("last_code", String),
)
# The alias `seen` looks through, made once.
SHOWN = MAILBOX.alias("seen_mailbox")


@dataclass(frozen=True, slots=True)
class MailEntry:
    id: uuid.UUID
    label: str
    space_id: uuid.UUID | None  # None: a person's own
    state: str  # `active`, `failing`, `needs_reconnect` or `paused`, as it is now
    last_code: str | None  # why, a `mail.*` code


def seen(user_id: uuid.UUID, moderated: Select[uuid.UUID] | None) -> ColumnElement[bool]:
    """Whether the notification's mailbox is hers or lies in a space she moderates."""
    shown = SHOWN
    hers = shown.c.owner_id == user_id
    whose = (
        hers if moderated is None else or_(hers, shown.c.space_id.in_(moderated.correlate(None)))
    )
    found = exists().where(shown.c.id == Notification.mailbox_id, whose).correlate_except(shown)
    return and_(Notification.mailbox_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The mailbox's columns for the entry (the list joins `MAILBOX`)."""
    state = case(
        (MAILBOX.c.state == "paused", MAILBOX.c.state),
        (MAILBOX.c.connector_id.is_(None), "needs_reconnect"),
        else_=MAILBOX.c.state,
    )
    return [MAILBOX.c.id, MAILBOX.c.label, MAILBOX.c.space_id, state, MAILBOX.c.last_code]


def entry(values: Sequence[object]) -> MailEntry | None:
    mailbox_id, label, space_id, state, last_code = values
    if not isinstance(mailbox_id, uuid.UUID):
        return None
    assert space_id is None or isinstance(space_id, uuid.UUID)
    code = str(last_code) if last_code is not None else None
    return MailEntry(mailbox_id, str(label), space_id, str(state), code)
