"""What a poll of the intake needs from its mailbox (plan M11 task 15b), copied in a
short transaction after the claim (`ToPoll`: plain values and the access, never the
row), so nothing is held while the provider answers (I5).

None when the row is no longer the one claimed (its `version` rose: a moderator's
change), or no longer due by the claim's rule (the intake off, resting, its access gone,
the provider's wait running): the caller lets its lease go. An access the key cannot
read is the same as none: 409 `mailbox.needs_reconnect` from `access.of_mailbox`, kept
as a failure by the caller.

The floor (what arrived at or after it may be taken, when the cursor is gone):
`intake_since` for IMAP (a new UIDVALIDITY: the index takes nothing twice); for Gmail
the last poll that read everything less `FLOOR_MARGIN` (an hour), never before
`intake_since` (an expired history reads only since then). IMAP's line stays
`intake_since` as the worker's clock set it (a server clock behind it moves the line of
"from the switch on" a little)."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import access
from app.modules.mail.access import MailboxRef, ref_of
from app.modules.mail.models import INTAKE_LIMITED, Mailbox, MailboxKind
from app.modules.mail.outcome import lock
from app.modules.mail.provider import Access

# Gmail dates a mail when it accepts it and lists it when delivered; the worker's clock
# may run ahead: an expired history is walked from an hour before the last whole poll
# (what was taken is passed by its ref before any fetch; review R15b-6).
FLOOR_MARGIN = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class ToPoll:
    org_id: uuid.UUID
    ref: MailboxRef
    access: Access
    cursor: str | None
    floor: datetime
    stuck_remote_id: str | None
    stuck_tries: int
    skipped: tuple[str, ...]  # of the open batch, passed for good (R15b-7)
    limited: bool  # limited when the poll began: told already


def floor_of(box: Mailbox) -> datetime:
    assert box.intake_since is not None
    if box.kind == MailboxKind.IMAP or box.last_polled_at is None:
        return box.intake_since
    return max(box.intake_since, box.last_polled_at - FLOOR_MARGIN)


async def to_poll(
    session: AsyncSession, mailbox_id: uuid.UUID, version: int, now: datetime
) -> ToPoll | None:
    box = await lock(session, mailbox_id)
    if box is None or box.version != version or not await _still_due(session, box, now):
        return None
    connector = await access.connector_of(session, box)
    if connector is None:
        return None
    given = await access.of_mailbox(session, box, connector)
    return ToPoll(
        org_id=box.org_id,
        ref=ref_of(box),
        access=given,
        cursor=box.poll_cursor,
        floor=floor_of(box),
        stuck_remote_id=box.stuck_remote_id,
        stuck_tries=box.stuck_tries,
        skipped=tuple(box.poll_skipped),
        limited=box.last_code == INTAKE_LIMITED,
    )


async def _still_due(session: AsyncSession, box: Mailbox, now: datetime) -> bool:
    found = await session.scalar(select(Mailbox.id).where(Mailbox.id == box.id, Mailbox.due(now)))
    return found is not None
