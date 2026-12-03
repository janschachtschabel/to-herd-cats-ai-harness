"""Letting a linked calendar go (plan M10 task 13c), in the caller's transaction, which
holds the link's account and the link locked. Locks follow the one order of linked
calendars, connector → account → link → event link → calendar (review R13c-2): the
events and their event links go first, the calendar is locked last.

- `release(..., keep_events=True)`: the link goes (its event links with it) and the
  calendar becomes a `local` calendar of the person's personal space: its events stay
  hers, writable, no longer synced.
- `release(..., keep_events=False)`: its events go outright (`_empty`), then the link,
  and the calendar is archived (`CalendarService.archive`, which then finds no link).
- `read_anew`: a mode to or from `busy_only` (the stored content would not match what
  the link keeps): the events go outright, the link forgets its token and page, and
  the next round reads the remote calendar whole in the new mode. Changes made here
  and not yet sent are given up with them; the person chose so.

`_empty` is set-based (review R13c-5): the people holding a notification about one of
its rows are found in one query, every row of the calendar (series, overrides,
tombstones) goes in one statement with what hangs on it by the foreign keys, one
`calendar.emptied` outbox event announces it (ids only; one `calendar.changed` live,
`calendars/live.py`) and each person noted is told her activity changed. Its cost does
not grow with the number of events.

A copy target unlinked lets its copies go first (`withdrawal.unlinked`, review R16-5):
their remote objects are kept under the account (with the remote calendar's id), so
the account's next round deletes them though the link is gone; the clearing of the
target is audited `calendar.copy_target_set` (R16-16).

Audited as `calendar.unlinked` (ids and whether the events were kept)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.outbox import emit
from app.modules.audit.recorder import record
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.live import EMPTIED
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.reminder_schedule import tell
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.models import CalendarLink, LinkStatus
from app.modules.calendars.sync.release_repository import ReleaseRepository
from app.modules.calendars.sync.withdrawal import before_deleting, unlinked


async def _empty(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    repo = ReleaseRepository(session, actor.org_id)
    noted = await repo.noted_people(link.calendar_id)
    await before_deleting(session, actor, CalendarEvent.calendar_id == link.calendar_id)
    await repo.delete_events(link.calendar_id)
    await emit(
        session,
        type=EMPTIED,
        actor=actor,
        space_id=link.space_id,
        subject_type="calendar",
        subject_id=link.calendar_id,
        payload={"calendar_id": str(link.calendar_id)},
    )
    for user_id in noted:
        await tell(session, actor.org_id, user_id)


async def release(
    session: AsyncSession, actor: Actor, link: CalendarLink, *, keep_events: bool
) -> None:
    details = {
        "account_id": str(link.account_id),
        "calendar_id": str(link.calendar_id),
        "keep_events": keep_events,
    }
    await record(session, actor, "calendar.unlinked", "calendar_link", link.id, details)
    repo = AccountRepository(session, actor.org_id)
    if not keep_events:
        await _empty(session, actor, link)
    await unlinked(session, actor, link)  # its copies, if it was the target (R16-5)
    calendar_id = link.calendar_id
    await repo.delete(link)  # its event links with it
    calendar = await repo.calendar(calendar_id)  # the calendar last
    if calendar is None:
        return
    if keep_events:
        calendar.kind = CalendarKind.LOCAL
        calendar.version += 1
        await session.flush()
        return
    await CalendarService(session).archive(actor, calendar.id, calendar.version)


async def read_anew(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    await _empty(session, actor, link)
    link.sync_token = link.sync_page = None
    link.state = LinkStatus.OK
    await session.flush()
