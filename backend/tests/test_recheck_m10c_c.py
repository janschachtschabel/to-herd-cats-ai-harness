"""Re-check of the M10c fix wave B (area C): proofs (each fails at c2e3bf3)."""

import asyncio
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.calendars import events
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.worker.upkeep import run_upkeep
from tests.factories import login
from tests.factories_calendar import listed, new_calendar
from tests.real_db import RealDb


async def test_rc_c1_an_event_made_while_its_calendar_is_archived_stays_behind(
    real_db: RealDb, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RC-M10c-C-1: since M10c-C-2 an archived calendar holds no event (`archiving.py`,
    the reason in `core/retention.py`), but `EventService.create` reads the calendar
    unlocked and inserts later: a create that read it before an archive committed
    (or that waits for the archive's row lock with its foreign key) writes its event
    into the archived calendar. Nobody reaches that row again (404 for everyone, no
    un-archive) and no rule removes it: C-2's leftover content, through a race. The
    same holds for every writer that reads the calendar unlocked (an import, an
    accepted proposal, a run's `create_event`)."""
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    other = await make_real_client(csrf=True)
    await login(other, real_db.owner_email)
    default = next(c for c in await listed(owner) if c["is_default"])
    calendar = await new_calendar(owner, default["space_id"], "Projekt")

    reached, go = asyncio.Event(), asyncio.Event()
    refusal = events.write_refusal

    async def held_back(*args: Any) -> Any:
        reached.set()  # the calendar is read (live), nothing inserted yet
        await go.wait()
        return await refusal(*args)

    monkeypatch.setattr(events, "write_refusal", held_back)
    creating = asyncio.create_task(
        other.post(
            f"/api/calendars/{calendar['id']}/events",
            json={
                "title": "Vertraulich",
                "starts_at": "2026-11-23T10:00:00+01:00",
                "ends_at": "2026-11-23T11:00:00+01:00",
                "time_zone": "Europe/Berlin",
            },
        )
    )
    await asyncio.wait_for(reached.wait(), timeout=10)
    gone = await owner.delete(
        f"/api/calendars/{calendar['id']}", params={"version": calendar["version"]}
    )
    assert gone.status_code == 204, gone.text
    go.set()
    answer = await creating
    # Fixed (ruling RC-M10c-C-1, option 1): the worker's upkeep empties what raced in.
    now = datetime.now(UTC)
    await run_upkeep(real_db.database, wall=now, now=now, limit=50)
    async with real_db.database.session_factory() as session:
        archived = await session.get(Calendar, calendar["id"])
        assert archived is not None and archived.archived_at is not None
        left = await session.scalar(
            select(func.count())
            .select_from(CalendarEvent)
            .where(CalendarEvent.calendar_id == archived.id)
        )
    assert left == 0, f"an event stays in the archived calendar (create: {answer.status_code})"
