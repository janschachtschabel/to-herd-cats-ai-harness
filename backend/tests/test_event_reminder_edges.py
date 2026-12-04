"""Edges of reminders (plan M10 task 6): a change of the event after its reminder fired
does not bring that occurrence back (`reminded_for`), nor does an override made for it
afterwards (the copy keeps it); reminders are a person's own (an agent has none); the
activity view lists a reminder for a member of the event's space who is not invited,
and drops it once she leaves the space."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import delete

from app.core.actor import Actor
from app.core.errors import Forbidden
from app.core.principal import Principal, SystemRole
from app.modules.calendars.reminders import ReminderService
from app.modules.spaces.models import SpaceMember
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import team
from tests.factories_reminders import FIRST, clock, fire_due, remind, reminded
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]


async def _entries(client: Any) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"limit": 100})
    assert r.status_code == 200, r.text
    return [e for e in r.json()["items"] if e["reason"] == "event_reminder"]


async def _patch(client: Any, event: dict[str, Any], params: dict[str, str], **body: Any) -> None:
    version = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await client.patch(
        f"/api/events/{event['id']}", params=params, json={"version": version, **body}
    )
    assert r.status_code == 200, r.text


async def test_a_change_after_a_reminder_fired_does_not_bring_it_back(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], rrule="FREQ=WEEKLY;COUNT=2")
    clock.set(FIRST - timedelta(minutes=10))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    clock.set(FIRST - timedelta(minutes=5))
    await _patch(t.organiser_client, event, {}, title="Umbenannt")
    await _patch(
        t.organiser_client, event, {"scope": "this", "occurrence": "2026-11-23T10:00:00"}, title="X"
    )
    assert await fire_due(session, clock) == []
    clock.set(FIRST + timedelta(weeks=1, minutes=-10))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert [r.occurs_at for r in await reminded(session, t.organiser)] == [
        FIRST,
        FIRST + timedelta(weeks=1),
    ]


async def test_reminders_are_a_persons_own(session: Any) -> None:
    agent = Actor(uuid.uuid4(), Principal.agent(uuid.uuid4()), SystemRole.MEMBER, frozenset())
    with pytest.raises(Forbidden) as refused:
        await ReminderService(session).set(agent, uuid.uuid4(), [10], version=1)
    assert refused.value.code == "event.reminders_people_only"
    with pytest.raises(Forbidden):
        await ReminderService(session).mine(agent, uuid.uuid4())


async def test_the_activity_lists_a_members_reminder_while_she_belongs(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"], title="Planung")
    await remind(t.reader_client, event["id"], 20)
    clock.set(FIRST - timedelta(minutes=20))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    [entry] = await _entries(t.reader_client)
    shown = entry["calendar_event"]
    assert (shown["title"], shown["redacted"], shown["response"]) == ("Planung", False, None)
    assert shown["occurs_at"] == "2026-11-23T09:00:00Z"
    await session.execute(
        delete(SpaceMember).where(
            SpaceMember.space_id == t.space.id, SpaceMember.member_id == t.reader.id
        )
    )
    assert await _entries(t.reader_client) == []
