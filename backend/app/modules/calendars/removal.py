"""Deleting series outright, with no tombstone (module review M10a, B-1): what left a
subscription's file (`subscription_import.py`) or a linked calendar's provider
(`sync/pull.py`, task 13b) is gone from its source, and nothing here reads it again.

Each series is announced deleted first with the live overrides that go along
(`event_writes.emit_change`, ids only; no `ON_ANNOUNCE` hooks: nothing is left to
reckon); the rows go with their overrides, attendees, reminders, notifications and
links by their foreign keys (`ON DELETE CASCADE`), and whoever held a notification
of one is told her activity changed. The caller locked the rows `FOR UPDATE`. Their
mirror copies' remote objects are kept first (`sync/withdrawal.before_deleting`, task
16, review R16-1), so the copies' accounts delete them at the provider.
`delete_outright` is the deletion alone, also for rows written as tombstones already
(a subscription's, re-check RC-M10a-1).
"""

import uuid
from collections.abc import Sequence

from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.event_writes import DELETED, emit_change
from app.modules.calendars.reminder_schedule import tell
from app.modules.calendars.removal_repository import RemovalRepository
from app.modules.calendars.sync.withdrawal import before_deleting


async def remove_outright(
    session: AsyncSession, actor: Actor, stale: Sequence[CalendarEvent]
) -> int:
    """Deletes the series (locked by the caller); the number deleted."""
    if not stale:
        return 0
    events = EventRepository(session, actor.org_id)
    for series in stale:
        overrides = await events.overrides_of(series.id)
        await emit_change(session, actor, series, DELETED, overrides=overrides)
    await delete_outright(session, actor, [series.id for series in stale])
    return len(stale)


async def delete_outright(session: AsyncSession, actor: Actor, ids: Sequence[uuid.UUID]) -> None:
    """Deletes the rows (locked by the caller, announced already where they were live:
    a subscription's tombstones, `subscription_import._sweep`) and tells whoever held
    a notification of one or of its overrides."""
    if not ids:
        return
    repo = RemovalRepository(session, actor.org_id)
    noted = await repo.noted_people(ids)
    await before_deleting(
        session, actor, or_(CalendarEvent.id.in_(ids), CalendarEvent.series_id.in_(ids))
    )
    await repo.delete_events(ids)
    for user_id in noted:
        await tell(session, actor.org_id, user_id)
