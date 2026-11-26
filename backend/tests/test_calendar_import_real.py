"""The import route end to end on a database that commits (review M10 task 7b): the
route's first transaction ends before the body is read and parsed in the child, the
import commits in its own, and a re-import of the same file leaves everything."""

from typing import Any

from sqlalchemy import func, select

from app.modules.audit.models import AuditLog
from app.modules.calendars.event_models import CalendarEvent
from tests.factories import login
from tests.factories_ical import ics, import_ics
from tests.test_review_7b import MOVED, SERIES


async def test_an_import_commits_and_a_second_leaves_it(
    real_db: Any, make_real_client: Any
) -> None:
    client = await make_real_client(csrf=True)
    await login(client, real_db.member_email)
    [mine] = (await client.get("/api/calendars")).json()["items"]
    first = await import_ics(client, mine["id"], ics(SERIES, MOVED))
    assert (first["created"], first["skipped"]) == (1, {}), first
    again = await import_ics(client, mine["id"], ics(SERIES, MOVED))
    assert (again["unchanged"], again["created"], again["updated"]) == (1, 0, 0), again
    async with real_db.database.session_factory() as session:
        rows = await session.scalars(
            select(CalendarEvent).where(
                CalendarEvent.calendar_id == mine["id"], CalendarEvent.deleted_at.is_(None)
            )
        )
        stored = sorted((r.recurrence_id is not None, r.title) for r in rows)
        assert stored == [(False, "Jour fixe"), (True, "Jour fixe (verschoben)")]
        audits = await session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(AuditLog.action == "calendar.imported", AuditLog.target_id == mine["id"])
        )
        assert audits == 2
