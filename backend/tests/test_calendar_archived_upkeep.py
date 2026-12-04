"""Rows left in an archived calendar go with the worker's upkeep (re-check RC-M10c-C-1):
a writer that read the calendar before an archive committed (a create, an import, an
accepted proposal, a run's `create_event`) may still insert into it. The upkeep
empties what it finds there through the archive's own path (`emptying.empty_calendar`:
copies kept for their accounts, the people noted told), in bounded batches."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.calendars.archived_rows import empty_archived
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import CalendarAccount
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from app.modules.calendars.sync.remote_ids import copy_id
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories import MakeUser
from tests.factories_calendar import new_calendar, new_event
from tests.factories_calendar_sync import clock, event_links
from tests.factories_copies import (
    SINGLE,
    google_for,
    invite,
    local_calendar,
    make_event,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.factories_invitations import team
from tests.factories_spaces import MakeSpace
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def _count(session: AsyncSession, *where: Any) -> int:
    return int(await session.scalar(select(func.count()).where(*where)) or 0)


async def test_the_upkeep_empties_an_archived_calendar_in_batches(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    t = await team(make_client, make_user, make_space)
    raced = await new_calendar(t.organiser_client, t.space.id, "Nachzügler")
    for i in range(5):
        made = await new_event(t.organiser_client, raced["id"], title=f"Termin {i}")
        session.add(
            Notification(
                org_id=t.outsider.org_id,
                user_id=t.outsider.id,
                reason=NotificationReason.INVITATION,
                calendar_event_id=uuid.UUID(made["id"]),
            )
        )
    await new_event(t.organiser_client, t.calendar["id"], title="Bleibt")
    calendar = await session.get(Calendar, uuid.UUID(raced["id"]))
    assert calendar is not None
    calendar.archived_at = datetime.now(UTC)  # as a create that raced the archive leaves it
    await session.flush()
    told = (EventOutbox.type == "activity.changed", EventOutbox.subject_id == t.outsider.id)
    told_before = await _count(session, *told)

    batches = []
    while (count := await empty_archived(session, 2)) > 0:
        batches.append(count)
    assert batches == [2, 2, 1]
    assert await _count(session, CalendarEvent.calendar_id == calendar.id) == 0
    assert await _count(session, CalendarEvent.calendar_id == uuid.UUID(t.calendar["id"])) == 1
    assert await _count(session, Notification.user_id == t.outsider.id) == 0
    assert await _count(session, *told) == told_before + 3  # once per batch she was in
    emptied = (EventOutbox.type == "calendar.emptied", EventOutbox.subject_id == calendar.id)
    assert await _count(session, *emptied) == 3


async def test_a_live_calendar_and_an_empty_archived_one_are_left_alone(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    t = await team(make_client, make_user, make_space)
    await new_event(t.organiser_client, t.calendar["id"])
    gone = await new_calendar(t.organiser_client, t.space.id, "Leer")
    r = await t.organiser_client.delete(
        f"/api/calendars/{gone['id']}", params={"version": gone["version"]}
    )
    assert r.status_code == 204, r.text
    assert await empty_archived(session, 10) == 0
    assert await _count(session, CalendarEvent.calendar_id == uuid.UUID(t.calendar["id"])) == 1


async def test_the_upkeep_keeps_a_copy_of_a_row_left_in_an_archived_calendar(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    """As archiving itself (R16-3): the copy's remote object is kept for Anna's account
    before the row goes, so her next round deletes it at Google."""
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    calendar_id = await local_calendar(real_db, organiser)
    event_id = await make_event(real_db, calendar_id, organiser, "Runde", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.next_sync_at = clock.now() + timedelta(hours=1)
        calendar = await session.get(Calendar, calendar_id)
        assert calendar is not None
        calendar.archived_at = datetime.now(UTC)  # the row raced the archive
    async with real_db.database.session_factory() as session, session.begin():
        assert await empty_archived(session, 10) == 1
    assert await event_links(real_db, at.link_id) == []
    async with real_db.database.session_factory() as session:
        kept = (await session.scalars(select(CalendarRemoteDeletion))).all()
    assert [k.remote_id for k in kept] == [copy_id(at.account_id, event_id, 0)]
