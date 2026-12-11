"""Archiving a calendar empties it at once (review M10c-C-2/C-3, `archiving.py`): an
archived calendar never comes back, so its events go for everyone, set-based as
unlinking does (`emptying.empty_calendar`): a few statements whatever the number of
events, one `calendar.emptied`, each person who held a notification of a row told her
activity changed, and one `calendar.archived` for the space's members (M10c-C-4)."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.calendars.event_models import CalendarEvent
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories import MakeUser
from tests.factories_calendar import new_calendar, new_event
from tests.factories_invitations import Team, team
from tests.factories_spaces import MakeSpace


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


async def _count(session: AsyncSession, *where: Any) -> int:
    return int(await session.scalar(select(func.count()).where(*where)) or 0)


async def _filled(t: Team, session: AsyncSession, n: int) -> dict[str, Any]:
    """A calendar of the team holding `n` events (a series among them), each noted in
    the outsider's activity."""
    calendar = await new_calendar(t.organiser_client, t.space.id, f"Kalender {n}")
    for i in range(n):
        fields: dict[str, Any] = {"title": f"Termin {i}"}
        if i == 0:
            fields["rrule"] = "FREQ=DAILY;COUNT=3"
        made = await new_event(t.organiser_client, calendar["id"], **fields)
        session.add(
            Notification(
                org_id=t.outsider.org_id,
                user_id=t.outsider.id,
                reason=NotificationReason.INVITATION,
                calendar_event_id=uuid.UUID(made["id"]),
            )
        )
    await session.flush()
    return calendar


async def _archived(t: Team, session: AsyncSession, n: int) -> int:
    calendar = await _filled(t, session, n)
    calendar_id = uuid.UUID(calendar["id"])
    told = (EventOutbox.type == "activity.changed", EventOutbox.subject_id == t.outsider.id)
    told_before = await _count(session, *told)
    with _counting(session) as statements:
        r = await t.organiser_client.delete(
            f"/api/calendars/{calendar['id']}", params={"version": calendar["version"]}
        )
    assert r.status_code == 204, r.text
    assert await _count(session, CalendarEvent.calendar_id == calendar_id) == 0
    assert await _count(session, Notification.user_id == t.outsider.id) == 0
    assert await _count(session, *told) == told_before + 1  # once, whatever the number
    for kind in ("calendar.emptied", "calendar.archived"):
        assert (
            await _count(session, EventOutbox.type == kind, EventOutbox.subject_id == calendar_id)
            == 1
        )
    assert (
        await _count(
            session,
            EventOutbox.type == "calendar_event.deleted",
            EventOutbox.space_id == t.space.id,
        )
        == 0
    )  # one event per calendar, not one per series
    return len(statements)


async def test_archiving_takes_the_same_statements_for_few_or_many_events(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    t = await team(make_client, make_user, make_space)
    few = await _archived(t, session, 2)
    many = await _archived(t, session, 12)
    assert many == few


async def test_an_empty_calendar_is_archived_without_an_emptied_event(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    t = await team(make_client, make_user, make_space)
    calendar_id = uuid.UUID(t.calendar["id"])
    r = await t.organiser_client.delete(
        f"/api/calendars/{calendar_id}", params={"version": t.calendar["version"]}
    )
    assert r.status_code == 204, r.text
    kinds = await session.scalars(
        select(EventOutbox.type).where(EventOutbox.subject_id == calendar_id)
    )
    assert "calendar.emptied" not in set(kinds.all())


async def test_a_refused_archive_keeps_the_events(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    """A stale version or a default calendar is refused before anything is deleted."""
    t = await team(make_client, make_user, make_space)
    await new_event(t.organiser_client, t.calendar["id"])
    stale = await t.organiser_client.delete(
        f"/api/calendars/{t.calendar['id']}", params={"version": t.calendar["version"] + 1}
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "calendar.version_conflict",
    )
    listed = (await t.organiser_client.get("/api/calendars")).json()["items"]
    default = next(c for c in listed if c["is_default"])  # her personal space's
    await new_event(t.organiser_client, default["id"])
    kept = await t.organiser_client.delete(
        f"/api/calendars/{default['id']}", params={"version": default["version"]}
    )
    assert (kept.status_code, kept.json()["error"]["code"]) == (409, "calendar.default_kept")
    for calendar_id in (t.calendar["id"], default["id"]):
        assert await _count(session, CalendarEvent.calendar_id == uuid.UUID(calendar_id)) == 1
