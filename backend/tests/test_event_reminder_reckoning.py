"""What reckoning reminders costs (review M10 task 6, R6-6): a write that moves an event
expands it once per row, however many reminders it has; a write that places no
occurrence anew (a title, the attendees) does not reckon at all; the due loop's claim
walks the partial index of `next_at` without sorting."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars import expansion, reminder_schedule
from app.modules.calendars.reminder_repository import due_query
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import put_attendees, team
from tests.factories_reminders import clock, remind
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]


def _counting(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    plain = expansion.effective

    def counted(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        return plain(*args, **kwargs)

    monkeypatch.setattr(reminder_schedule, "effective", counted)
    return calls


async def _patch(client: Any, event: dict[str, Any], **body: Any) -> dict[str, Any]:
    version = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await client.patch(f"/api/events/{event['id']}", json={"version": version, **body})
    assert r.status_code == 200, r.text
    changed: dict[str, Any] = r.json()
    return changed


async def test_a_move_expands_the_event_once_however_many_reminders_it_has(
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY")
    calls = _counting(monkeypatch)
    await _patch(t.organiser_client, event, ends_at="2026-11-23T11:30:00+01:00")
    alone = len(calls)
    assert alone > 0
    await remind(t.reader_client, event["id"], 10, 20, 30)
    await remind(t.writer_client, event["id"], 10, 20, 30)
    calls.clear()
    await _patch(t.organiser_client, event, ends_at="2026-11-23T11:00:00+01:00")
    assert len(calls) == alone


async def test_a_write_that_places_no_occurrence_anew_does_not_reckon(
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY")
    await remind(t.reader_client, event["id"], 10, 20, 30)
    calls = _counting(monkeypatch)
    changed = await _patch(t.organiser_client, event, title="Neu", location="Raum 2")
    person = {"type": "user", "id": str(t.writer.id)}
    r = await put_attendees(t.organiser_client, event, [person], changed["event"]["version"])
    assert r.status_code == 200, r.text
    assert calls == []


async def test_the_claim_walks_the_index_of_next_at_without_sorting(
    session: AsyncSession,
) -> None:
    stmt = due_query(datetime(2026, 11, 23, tzinfo=UTC), ())
    sql = stmt.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    await session.execute(text("SET LOCAL enable_seqscan = off"))
    plan = "\n".join((await session.execute(text(f"EXPLAIN {sql}"))).scalars().all())
    assert "ix_calendar_event_reminder_due" in plan, plan
    assert "Sort" not in plan, plan
