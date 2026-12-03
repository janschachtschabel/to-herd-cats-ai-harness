"""Letting a linked calendar go (plan M10 task 13c), in the caller's transaction, the
link locked after its account (as a round's write takes them):

- `release(..., keep_events=True)`: the link goes (its event links with it) and the
  calendar becomes a `local` calendar of the person's personal space: its events stay
  hers, writable, no longer synced.
- `release(..., keep_events=False)`: its events go outright (`removal.remove_outright`:
  announced, whoever held a notification of one is told) with its tombstones, and the
  calendar is archived (`CalendarService.archive`, which takes the link along).
- `read_anew`: a mode to or from `busy_only` (the stored content would not match what
  the link keeps): the events and tombstones go outright, the link forgets its token
  and page, and the next round reads the remote calendar whole in the new mode.
  Changes made here and not yet sent are given up with them; the person chose so.

Audited as `calendar.unlinked` (ids and whether the events were kept)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.removal import remove_outright
from app.modules.calendars.service import CalendarService
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.models import CalendarLink, LinkStatus


async def _empty(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    repo = AccountRepository(session, actor.org_id)
    await remove_outright(session, actor, await repo.live_series(link.calendar_id))
    await repo.delete_tombstones(link.calendar_id)


async def release(
    session: AsyncSession, actor: Actor, link: CalendarLink, *, keep_events: bool
) -> None:
    details = {
        "account_id": str(link.account_id),
        "calendar_id": str(link.calendar_id),
        "keep_events": keep_events,
    }
    await record(session, actor, "calendar.unlinked", "calendar_link", link.id, details)
    calendar = await AccountRepository(session, actor.org_id).calendar(link.calendar_id)
    if keep_events:
        await AccountRepository(session, actor.org_id).delete(link)
        if calendar is not None:
            calendar.kind = CalendarKind.LOCAL
            calendar.version += 1
            await session.flush()
        return
    await _empty(session, actor, link)
    await AccountRepository(session, actor.org_id).delete(link)
    if calendar is not None:
        await CalendarService(session).archive(actor, calendar.id, calendar.version)


async def read_anew(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    await _empty(session, actor, link)
    link.sync_token = link.sync_page = None
    link.state = LinkStatus.OK
    await session.flush()
