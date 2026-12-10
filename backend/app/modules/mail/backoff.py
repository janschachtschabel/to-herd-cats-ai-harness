"""Leaving a mailbox alone for a while (plan M11 decision 13, task 12): the short
circuit in the row.

- `before_call(session, mailbox_id, now)`: before `mailbox.not_before`, nothing is
  asked: 503 `mail.backing_off` with `Retry-After` (the seconds left, at least one).
- `after_call(session, mailbox_id, outcome, now, route_version=, began=)`: what the
  provider's answer leaves (`began`: when the call passed `before_call`, else `now`).
  - Answered (`None`, or a failure about the request, not the mailbox: a mail not
    there, too large, a search too broad, a stale cursor): the timeouts in a row
    reset, nothing to wait for, an active mailbox's `last_code` cleared; but a wait
    or rest set after the call began stays, timeouts included (review M11 R12-1).
  - `mail.timeout`: one more in a row; the third (`IN_A_ROW`) and every one after it
    sets `not_before = now + REST` (a minute).
  - `Throttled`: `not_before = now + retry_after` (at most `LONGEST_WAIT`, an hour).
  - A refusal of the credentials (`NotAuthorized`): a usable mailbox turns
    `needs_reconnect`, unless its route changed since the call began; on the turn
    its people are told (`notifications.refused`, `mail_paused`, task 15a).
  - Any other failure: its code in `last_code`.
- Each runs in a short transaction of the caller's (`InboxService` ends it right
  after) and never raises `mailbox.version`: a person's change at the version she read
  never loses against a timeout. Codes only, never a server's words (I9)."""

import math
import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.modules.mail import notifications
from app.modules.mail.backoff_repository import BackoffRepository
from app.modules.mail.provider import (
    BACKING_OFF,
    CURSOR_STALE,
    NOT_FOUND,
    SEARCH_TOO_BROAD,
    TIMEOUT,
    TOO_LARGE,
    MailFailed,
    NotAuthorized,
    Throttled,
)

IN_A_ROW = 3
REST = timedelta(minutes=1)
LONGEST_WAIT = timedelta(hours=1)
# Failures that say the provider answered: about the mail or the request asked.
ANSWERED = frozenset({NOT_FOUND, TOO_LARGE, SEARCH_TOO_BROAD, CURSOR_STALE})


class BackingOff(AppError):
    """The mailbox's provider is left alone until `Retry-After`."""

    status_code = 503
    code = BACKING_OFF

    def __init__(self, retry_after: int) -> None:
        super().__init__("The mailbox's server is left alone for a moment")
        self.retry_after = retry_after


async def before_call(session: AsyncSession, mailbox_id: uuid.UUID, now: datetime) -> None:
    until = await BackoffRepository(session).not_before(mailbox_id)
    if until is not None and now < until:
        raise BackingOff(max(1, math.ceil((until - now).total_seconds())))


async def after_call(
    session: AsyncSession,
    mailbox_id: uuid.UUID,
    outcome: MailFailed | None,
    now: datetime,
    *,
    route_version: int,
    began: datetime | None = None,
) -> None:
    repo = BackoffRepository(session)
    if outcome is None or outcome.code in ANSWERED:
        await repo.reached(mailbox_id, now if began is None else began)
    elif outcome.code == TIMEOUT:
        await repo.timed_out(mailbox_id, outcome.code, in_a_row=IN_A_ROW, until=now + REST)
    elif isinstance(outcome, Throttled):
        wait = min(timedelta(seconds=max(1, outcome.retry_after)), LONGEST_WAIT)
        await repo.throttled(mailbox_id, outcome.code, now + wait)
    else:
        refused = isinstance(outcome, NotAuthorized)
        turned = await repo.failed(
            mailbox_id, outcome.code, refused=refused, route_version=route_version
        )
        if turned is not None:
            await notifications.refused(session, turned, mailbox_id)
