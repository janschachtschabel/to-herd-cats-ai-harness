"""Removing a link's mirrored events is set-based (review R13c-5, rulings on task 13c):
unlinking without keeping them, disconnecting so, and a mode change to or from
`busy_only` take a few statements per calendar whatever the number of events; the
people told are found in one query, one `calendar.emptied` goes out per calendar (one
`calendar.changed` live), and the foreign keys take the rest."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event, EventOutbox
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.live import live_event
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_calendar_accounts import LINKS, Syncing, connect, link, syncing

__all__ = ["syncing"]


@contextmanager
def _counting(session: AsyncSession) -> Iterator[list[str]]:
    sync_conn = session.sync_session.connection()
    statements: list[str] = []

    def _count(conn, cursor, statement, *args) -> None:  # type: ignore[no-untyped-def]
        statements.append(statement)

    event.listen(sync_conn, "before_cursor_execute", _count)
    try:
        yield statements
    finally:
        event.remove(sync_conn, "before_cursor_execute", _count)


async def _filled(syncing: Syncing, session: AsyncSession, n: int) -> dict[str, Any]:
    """A two-way link whose calendar holds `n` events (a series with an override among
    them), each noted in the admin's activity."""
    syncing.fake.calendar(f"cal-{n}", "Arbeit")
    made = await connect(syncing.client, f"https://dav{n}.example.com")
    linked = await link(syncing.client, made["id"], f"cal-{n}")
    for i in range(n):
        body: dict[str, Any] = {
            "title": f"Termin {i}",
            "starts_at": f"2026-11-{10 + i:02d}T09:00:00Z",
            "ends_at": f"2026-11-{10 + i:02d}T10:00:00Z",
        }
        if i == 0:
            body["rrule"] = "FREQ=DAILY;COUNT=3"
        r = await syncing.client.post(f"/api/calendars/{linked['calendar_id']}/events", json=body)
        assert r.status_code == 201, r.text
        session.add(
            Notification(
                org_id=syncing.person.org_id,
                user_id=syncing.admin.id,
                reason=NotificationReason.INVITATION,
                calendar_event_id=uuid.UUID(r.json()["id"]),
            )
        )
    await session.flush()
    return linked


async def _rows(session: AsyncSession, calendar_id: str) -> int:
    found = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.calendar_id == uuid.UUID(calendar_id))
    )
    return int(found or 0)


async def _outbox(session: AsyncSession, subject: str, kind: str) -> int:
    found = await session.scalar(
        select(func.count())
        .select_from(EventOutbox)
        .where(EventOutbox.type == kind, EventOutbox.subject_id == uuid.UUID(subject))
    )
    return int(found or 0)


async def _unlinked(syncing: Syncing, session: AsyncSession, n: int) -> int:
    linked = await _filled(syncing, session, n)
    with _counting(session) as statements:
        r = await syncing.client.delete(f"{LINKS}/{linked['id']}", params={"keep_events": False})
    assert r.status_code == 204, r.text
    assert await _rows(session, linked["calendar_id"]) == 0  # overrides and tombstones too
    assert await _outbox(session, linked["calendar_id"], "calendar.emptied") == 1
    told = await session.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == syncing.admin.id)
    )
    assert told == 0  # the notifications went with their events
    return len(statements)


async def test_unlinking_takes_the_same_statements_for_few_or_many_events(
    syncing: Syncing, session: AsyncSession
) -> None:
    few = await _unlinked(syncing, session, 2)
    many = await _unlinked(syncing, session, 12)
    assert many == few
    deleted = await session.scalar(
        select(func.count())
        .select_from(EventOutbox)
        .where(EventOutbox.type == "calendar_event.deleted")
    )
    assert deleted == 0  # one event per calendar, not one per series
    emptied = await session.scalar(
        select(EventOutbox).where(EventOutbox.type == "calendar.emptied").limit(1)
    )
    assert emptied is not None
    live = live_event(Event.of(emptied))  # the space's members reload the calendar
    assert live is not None and (live.name, live.calendar_id) == (
        "calendar.changed",
        emptied.subject_id,
    )


async def test_a_mode_to_busy_only_empties_the_calendar_in_a_few_statements(
    syncing: Syncing, session: AsyncSession
) -> None:
    counts = []
    for n in (2, 9):
        linked = await _filled(syncing, session, n)
        with _counting(session) as statements:
            r = await syncing.client.patch(
                f"{LINKS}/{linked['id']}", json={"mode": "busy_only", "version": 1}
            )
        assert r.status_code == 200, r.text
        assert await _rows(session, linked["calendar_id"]) == 0
        assert await _outbox(session, linked["calendar_id"], "calendar.emptied") == 1
        counts.append(len(statements))
    assert counts[0] == counts[1]
