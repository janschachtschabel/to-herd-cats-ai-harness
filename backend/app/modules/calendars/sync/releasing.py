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

`_empty` is `calendars/emptying.empty_calendar` (set-based, review R13c-5): a few
statements per calendar whatever the number of its events, one `calendar.emptied`,
each person who held a notification of a row told her activity changed.

A copy target unlinked lets its copies go first (`withdrawal.unlinked`, review R16-5):
their remote objects are kept under the account (with the remote calendar's id), so
the account's next round deletes them though the link is gone; the clearing of the
target is audited `calendar.copy_target_set` (R16-16).

Audited as `calendar.unlinked` (ids and whether the events were kept)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.emptying import empty_calendar
from app.modules.calendars.live import CHANGED, announce
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.models import CalendarLink, LinkStatus
from app.modules.calendars.sync.withdrawal import unlinked


async def _empty(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    await empty_calendar(session, actor, link.space_id, link.calendar_id)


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
        await announce(session, actor, CHANGED, calendar.space_id, calendar.id)  # M10c-C-4
        return
    await CalendarService(session).archive(actor, calendar.id, calendar.version)


async def read_anew(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    await _empty(session, actor, link)
    link.sync_token = link.sync_page = None
    link.state = LinkStatus.OK
    await session.flush()
