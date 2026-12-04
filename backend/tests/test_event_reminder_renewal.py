"""Renewing reminders (review M10 task 6, R6-1, R6-3, R6-7): a further reminder of one
occurrence renews its notification and announces it (ids only); setting one's
reminders again keeps the occurrence a kept reminder last reminded of, so it does not
fire twice; a write that leaves the reminded occurrence where it was does not bring it
back; an agent's answer gives no agent a reminder."""

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.reminder_effects import after_response
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import team
from tests.factories_reminders import FIRST, at, clock, fire_due, remind, reminded
from tests.factories_spaces import MakeSpace
from tests.factories_writing import events
from tests.support.clock import SettableClock

__all__ = ["clock"]


async def _reminder_rows(session: Any, user_id: uuid.UUID) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.reason == NotificationReason.EVENT_REMINDER,
        )
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())


async def test_a_further_reminder_renews_the_notification_and_announces_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 60, 10)
    clock.set(FIRST - timedelta(minutes=60))
    await fire_due(session, clock)
    [first] = await _reminder_rows(session, t.reader.id)
    first.read_at = first.done_at = first.created_at
    created, first_id = first.created_at, first.id
    await session.flush()
    clock.set(FIRST - timedelta(minutes=10))
    await fire_due(session, clock)
    [renewed] = await _reminder_rows(session, t.reader.id)  # one per occurrence
    assert renewed.occurs_at == FIRST
    assert renewed.id > first_id  # on top: the activity lists by id, newest first
    assert (renewed.read_at, renewed.done_at) == (None, None)
    assert renewed.created_at >= created
    told = [
        e.payload["notification_id"]
        for e in await events(session, "notification.created")
        if e.payload["user_id"] == str(t.reader.id)
    ]
    assert told == [str(first_id), str(renewed.id)]


async def test_setting_reminders_again_keeps_what_a_kept_one_reminded_of(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])
    await remind(t.reader_client, event["id"], 60)
    clock.set(FIRST - timedelta(minutes=60))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    clock.set(FIRST - timedelta(minutes=55))
    await remind(t.reader_client, event["id"], 60, 10)  # the 60 stays, reminded of
    assert await fire_due(session, clock) == []
    clock.set(FIRST - timedelta(minutes=10))
    assert len(await fire_due(session, clock)) == 2  # her 10 and the organiser's


async def test_a_write_that_leaves_the_reminded_occurrence_does_not_bring_it_back(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=3")
    await remind(t.reader_client, event["id"], 30)
    clock.set(FIRST - timedelta(minutes=5))
    assert len(await fire_due(session, clock)) == 2  # hers and the organiser's
    version = (await t.organiser_client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await t.organiser_client.delete(  # the second week goes (an EXDATE)
        f"/api/events/{event['id']}",
        params={"scope": "this", "occurrence": "2026-11-30T10:00:00", "version": version},
    )
    assert r.status_code == 204, r.text
    r = await t.organiser_client.patch(  # the third week an hour later (an override)
        f"/api/events/{event['id']}",
        params={"scope": "this", "occurrence": "2026-12-07T10:00:00"},
        json={
            "version": version + 1,
            "starts_at": "2026-12-07T11:00:00+01:00",
            "ends_at": "2026-12-07T12:00:00+01:00",
        },
    )
    assert r.status_code == 200, r.text
    assert await fire_due(session, clock) == []
    clock.set(at("2026-12-07T09:30Z"))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert [r.occurs_at for r in await reminded(session, t.reader)] == [
        FIRST,
        at("2026-12-07T10:00Z"),
    ]


async def test_an_agents_answer_gives_no_agent_a_reminder(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    made = await new_event(t.organiser_client, t.calendar["id"])
    event = await session.get(CalendarEvent, uuid.UUID(made["id"]))
    agent = Actor(event.org_id, Principal.agent(uuid.uuid4()), SystemRole.MEMBER, frozenset())
    await after_response(session, agent, event, Response.ACCEPTED)
    await after_response(session, agent, event, Response.DECLINED)
    rows = await session.scalars(
        select(CalendarEventReminder.user_id).where(CalendarEventReminder.event_id == event.id)
    )
    assert list(rows.all()) == [t.organiser.id]
