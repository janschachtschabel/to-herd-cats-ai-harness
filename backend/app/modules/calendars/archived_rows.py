"""Rows left in archived calendars (re-check RC-M10c-C-1): archiving empties a
calendar (`archiving.archive_calendar`), but a writer that read the calendar before
the archive committed (a create, an import, an accepted proposal, a run's
`create_event`) may still insert into it afterwards. The worker's upkeep
(`worker/upkeep.py`) takes such rows a bounded batch at a time and empties them
through the archive's own path (`emptying.empty_calendar`: the copies' event links
locked and their remote objects kept, the people noted told, one `calendar.emptied`
per calendar), acting as the installation (`subscription_import.system_actor`)."""

from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.emptying import empty_calendar
from app.modules.calendars.subscription_import import system_actor
from app.modules.calendars.sync.release_repository import left_in_archived


async def empty_archived(session: AsyncSession, limit: int) -> int:
    """Up to `limit` rows of archived calendars outright (the caller's transaction);
    how many were found."""
    found = await left_in_archived(session, limit)
    batches = defaultdict(list)
    for row in found:
        batches[(row.org_id, row.space_id, row.calendar_id)].append(row.id)
    for (org_id, space_id, calendar_id), ids in sorted(batches.items()):
        await empty_calendar(session, system_actor(org_id), space_id, calendar_id, among=ids)
    return len(found)
