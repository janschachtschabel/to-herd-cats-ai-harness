"""Notifications about a linked calendar's account in the activity view (plan M10 task
13c).

`calendars` builds on messaging, so its tables are named here, not imported (as in
`activity_subscriptions.py`). A `calendar_sync` notification (the account turned
`failing` or `needs_reconnect`, kept a conflict, or a link of it turned too large or
gone at its provider) is
seen by the account's person alone while the account exists (the notification goes
with it, `ON DELETE CASCADE`); the entry names the account by its provider and says
what holds now: its state, its last code (never text of an answer), how many of its
conflicts are kept and how many of its links are too large or gone. Nothing of an
event.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import (
    ColumnElement,
    SQLColumnExpression,
    String,
    Uuid,
    and_,
    column,
    exists,
    func,
    select,
    table,
)

from app.modules.messaging.notification_models import Notification

ACCOUNT = table(
    "calendar_account",
    column("id", Uuid),
    column("user_id", Uuid),
    column("provider", String),
    column("state", String),
    column("last_code", String),
)
CONFLICT = table("calendar_sync_conflict", column("id", Uuid), column("account_id", Uuid))
LINK = table(
    "calendar_link", column("id", Uuid), column("account_id", Uuid), column("state", String)
)
# The aliases `seen` and the counts look through, made once.
SHOWN = ACCOUNT.alias("seen_calendar_account")
COUNTED_CONFLICT = CONFLICT.alias("counted_sync_conflict")
COUNTED_LINK = LINK.alias("counted_calendar_link")


@dataclass(frozen=True, slots=True)
class AccountEntry:
    id: uuid.UUID
    provider: str
    state: str
    last_code: str | None
    conflicts: int
    too_large: int
    gone: int


def seen(user_id: uuid.UUID) -> ColumnElement[bool]:
    """Whether the notification's account is the person's own."""
    shown = SHOWN
    found = (
        exists()
        .where(shown.c.id == Notification.calendar_account_id, shown.c.user_id == user_id)
        .correlate_except(shown)
    )
    return and_(Notification.calendar_account_id.is_not(None), found)


def columns() -> list[SQLColumnExpression[Any]]:
    """The account's columns for the entry (the list joins `ACCOUNT`)."""
    conflicts = (
        select(func.count())
        .where(COUNTED_CONFLICT.c.account_id == ACCOUNT.c.id)
        .correlate(ACCOUNT)
        .scalar_subquery()
    )
    return [
        ACCOUNT.c.id,
        ACCOUNT.c.provider,
        ACCOUNT.c.state,
        ACCOUNT.c.last_code,
        conflicts,
        _links("too_large"),
        _links("gone"),
    ]


def _links(state: str) -> Any:
    return (
        select(func.count())
        .where(COUNTED_LINK.c.account_id == ACCOUNT.c.id, COUNTED_LINK.c.state == state)
        .correlate(ACCOUNT)
        .scalar_subquery()
    )


def entry(values: Sequence[object]) -> AccountEntry | None:
    account_id, provider, state, last_code, conflicts, too_large, gone = values
    if not isinstance(account_id, uuid.UUID):
        return None
    code = str(last_code) if last_code is not None else None
    counted = int(str(conflicts)), int(str(too_large)), int(str(gone))
    return AccountEntry(account_id, str(provider), str(state), code, *counted)
