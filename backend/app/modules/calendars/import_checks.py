"""What an import checks before it writes over stored rows (plan M10 task 7b): full
sight of every row it would write (`ical.private_untouched` otherwise) and the
visibility rule (`ical.visibility_organiser_only`)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.calendars import sight
from app.modules.calendars.event_models import CalendarEvent, EventVisibility
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.sight import Seen, Sight

PRIVATE_UNTOUCHED = "ical.private_untouched"
VISIBILITY_ORGANISER_ONLY = "ical.visibility_organiser_only"


async def require_full_sight(
    session: AsyncSession, actor: Actor, rows: list[CalendarEvent]
) -> tuple[Seen, list[CalendarEvent]]:
    """The series as the importer sees it, if she sees it and every override in full
    (the import reads the space: it passed `calendar.moderate` there), and the rows
    she sees in full by admin power alone."""
    attended = await EventRepository(session, actor.org_id).attended(rows, sight.attends_sql(actor))
    by_power = []
    for row in rows:
        attends = row.id in attended
        shown = sight.of(actor, row, reads=True, attends=attends, named=True)
        if shown is not Sight.FULL:
            raise Skip(PRIVATE_UNTOUCHED)
        if sight.by_admin_power(actor, row, reads=True, attends=attends, named=True):
            by_power.append(row)
    master = rows[0]
    return Seen(master, Sight.FULL, attends=master.id in attended), by_power


def require_visibility(
    actor: Actor, master: CalendarEvent, overrides: list[CalendarEvent], draft: EventDraft
) -> None:
    """Only its organiser or an admin changes an event's visibility (task 3b): the
    series', a stored override's, or that of an occurrence the file overrides anew
    (its visibility would be the series', R7b-5)."""
    if sight.organises(actor, master) or sight.admin_power(actor):
        return
    if EventVisibility(draft.content.visibility.value) != master.visibility:
        raise Skip(VISIBILITY_ORGANISER_ONLY)
    stored = {o.recurrence_id: o.visibility for o in overrides}
    for override in draft.overrides:
        now = stored.get(override.recurrence_id, master.visibility)
        if EventVisibility(override.content.visibility.value) != now:
            raise Skip(VISIBILITY_ORGANISER_ONLY)
