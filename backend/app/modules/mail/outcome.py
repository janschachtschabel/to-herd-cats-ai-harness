"""What a poll of the intake leaves on its mailbox (plan M11 decision 17, task 15b),
written in the poll's short transactions with the row locked; like
`calendars/subscription_outcome.py`.

- Only the worker whose lease is still the row's writes (`held`): one that outlived
  its lease writes nothing (`LOST`). A mailbox changed meanwhile by its moderators
  (its `version` rose: the intake switched, a new route, "Prüfen") takes nothing of the
  poll begun before; its lease is let go (`CHANGED`).
- `succeeded`: everything new read; failures forgotten (`failing` → `active`), due
  again `HERD_MAIL_POLL_MINUTES` later. `more`: work left (a round's share, its mails,
  the lease's margin, a mail to try again): due at once.
- `failed`: the code kept (never a server's text), failures counted (`failing`), due
  again after a backoff (`BACKOFF` doubling, at most the interval); the fifth in a row
  (`MAX_FAILURES`) pauses it (`paused`, `failures`; `version` rises) and tells its
  moderators (`notifications.paused`, reason `mail_paused`).
- `throttled`: the provider's wait (`not_before`, `backoff.after_call`) is the next
  poll's time. `released`: the gate or the reader's slots were full: due in a minute.
- `limited`: `intake.HOURLY` tickets in the last hour: `last_code`
  `mail.intake_limited`, the moderators told once (not again while it stays limited),
  due again after the interval; the cursor stays.

Nothing here raises `version` but the pause."""

import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import notifications
from app.modules.mail.intake import LIMITED
from app.modules.mail.models import MAX_FAILURES, Mailbox, MailboxState, PauseCode

BACKOFF = timedelta(minutes=5)
BUSY_WAIT = timedelta(minutes=1)
STUCK_TRIES = 3  # failed fetches or writes of one mail before it is skipped


class Held(StrEnum):
    OURS = "ours"
    CHANGED = "changed"
    LOST = "lost"


async def lock(session: AsyncSession, mailbox_id: uuid.UUID) -> Mailbox | None:
    stmt = (
        select(Mailbox)
        .where(Mailbox.id == mailbox_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return await session.scalar(stmt)


async def held(
    session: AsyncSession, mailbox_id: uuid.UUID, until: datetime, version: int
) -> tuple[Held, Mailbox | None]:
    row = await lock(session, mailbox_id)
    if row is None or row.leased_until != until:
        return Held.LOST, None
    if row.version != version:
        row.leased_until = None
        await session.flush()
        return Held.CHANGED, row
    return Held.OURS, row


async def let_go(session: AsyncSession, mailbox_id: uuid.UUID, until: datetime) -> None:
    """The lease given back, nothing else written (the claimed row is no longer due)."""
    row = await lock(session, mailbox_id)
    if row is not None and row.leased_until == until:
        row.leased_until = None
        await session.flush()


def _next(row: Mailbox, at: datetime) -> None:
    row.next_poll_at = at if row.not_before is None else max(at, row.not_before)
    row.leased_until = None


def succeeded(row: Mailbox, now: datetime, interval: timedelta) -> None:
    row.failures = 0
    if row.state == MailboxState.FAILING:
        row.state = MailboxState.ACTIVE.value
    _next(row, now + interval)


def more(row: Mailbox, now: datetime) -> None:
    _next(row, now)


def released(row: Mailbox, now: datetime) -> None:
    _next(row, now + BUSY_WAIT)


def throttled(row: Mailbox, now: datetime) -> None:
    _next(row, now)  # never before the provider's wait, `not_before`


def stuck(row: Mailbox, remote_id: str) -> None:
    """One more failed try of the mail `remote_id`."""
    if row.stuck_remote_id == remote_id:
        row.stuck_tries += 1
    else:
        row.stuck_remote_id, row.stuck_tries = remote_id, 1


def unstuck(row: Mailbox, remote_id: str) -> None:
    if row.stuck_remote_id == remote_id:
        row.stuck_remote_id, row.stuck_tries = None, 0


async def failed(
    session: AsyncSession, row: Mailbox, code: str, now: datetime, interval: timedelta
) -> bool:
    """Whether this failure paused the intake (a mailbox no longer usable, e.g. turned
    `needs_reconnect` by the call's refusal, only waits)."""
    if row.state not in (MailboxState.ACTIVE, MailboxState.FAILING):
        _next(row, now + interval)
        await session.flush()
        return False
    row.failures += 1
    row.last_code = code
    if row.failures < MAX_FAILURES:
        row.state = MailboxState.FAILING.value
        _next(row, now + min(BACKOFF * 2 ** (row.failures - 1), interval))
        await session.flush()
        return False
    row.state, row.pause_code = MailboxState.PAUSED.value, PauseCode.FAILURES.value
    row.version += 1
    _next(row, now + interval)
    await session.flush()
    await notifications.paused(session, row, code)
    return True


async def limited(
    session: AsyncSession, row: Mailbox, now: datetime, interval: timedelta, *, told: bool
) -> None:
    """The hour's tickets reached; the moderators told unless `told` (it was limited
    when the poll began)."""
    _next(row, now + interval)
    if told:
        row.last_code = LIMITED
        await session.flush()
    else:
        await notifications.paused(session, row, LIMITED)
