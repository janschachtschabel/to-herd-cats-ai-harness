"""A change made here goes out at once (plan M10 decision 13, task 13b): the outbox
handler of `calendar_event.*` (registered in `calendars/handlers.py`).

For an event (or an override: its series) in a calendar with a `two_way` link, its
event link is marked `dirty` when the event's hash now differs from the one last
reconciled, or it is gone (a deletion to send), and the account is brought forward
(due now). An event made here with no event link yet only brings the account forward
(the push finds it). A write that changed nothing reconciled (a reminder, an answer
of someone else of the system, a pull's own write) marks nothing, so it neither sends
nor wakes anything; her own answer (`calendar_event.responded`, task 14) is reconciled
content and goes out. The hash is the one the push compares: the event as the account's
person sees it (`local.rows_of`); a row that no longer reads marks nothing. A change
during a provider's wait or a backoff waits for it (`bring_forward`, review R13b-4).
Idempotent: run again, it finds the same.

Locks (review R13c-2): the accounts of the event's links first, in id order
(`hold_accounts_of_event`), then the event links: the order connector → account →
link → event link → calendar every path keeps, so a mark never waits in a circle with
unlinking, disconnecting or a mode change, which take the account first.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.outbox import Event
from app.modules.calendars.sync.local import Unreadable, person, rows_of
from app.modules.calendars.sync.models import EventLinkState
from app.modules.calendars.sync.repository import SyncRepository

CLOCK: Clock = SYSTEM_CLOCK  # tests swap it


async def on_change(session: AsyncSession, event: Event) -> None:
    repo = SyncRepository(session, event.org_id)
    row = await repo.event_row(event.subject_id)
    if row is None:
        return  # deleted outright (a pull's own removal): nothing to send
    master_id = row.series_id or row.id
    now = CLOCK.now()
    await repo.hold_accounts_of_event(master_id)  # account before event link (R13c-2)
    found = await repo.links_of_event(master_id)
    if not found:
        account_id = await repo.two_way_account(row.calendar_id)
        if account_id is not None and row.deleted_at is None and row.series_id is None:
            await repo.bring_forward(account_id, now)
        return
    for known, account_id, user_id in found:
        try:
            rows = await rows_of(
                session, await person(session, user_id), master_id, busy_only=False
            )
        except Unreadable:
            continue
        if rows is not None and rows.hash == known.content_hash:
            continue
        if known.state != EventLinkState.PENDING:
            known.state = EventLinkState.DIRTY
        known.version += 1
        await repo.bring_forward(account_id, now)
