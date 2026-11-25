"""The private event on the reminder path (plan M10 review focus 2, task 6): a reader of
its calendar, who sees it only as "busy", may set reminders on it; what reaches her
(the answers of the reminder routes, the notification written, its live announcement
in the outbox, the activity entry) carries ids and times only, never its content. Its
organiser's entry names it in full."""

import json
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from tests.factories_calendar import SECRET, PrivateEvent
from tests.factories_reminders import FIRST, clock, fire_due, put_reminders, reminded
from tests.support.clock import SettableClock

__all__ = ["clock"]


async def _entries(client: Any) -> list[dict[str, Any]]:
    r = await client.get("/api/activity", params={"limit": 100})
    assert r.status_code == 200, r.text
    items: list[dict[str, Any]] = r.json()["items"]
    return [item for item in items if item["reason"] == "event_reminder"]


@pytest.mark.parametrize("path", ["reminder"])
async def test_a_private_event_is_only_busy_on_every_path(
    path: str, private_event: PrivateEvent, session: AsyncSession, clock: SettableClock
) -> None:
    p = private_event
    event_id = p.event["id"]
    r = await put_reminders(p.reader_client, event_id, [10])
    assert r.status_code == 200, r.text
    assert SECRET not in r.text
    read = await p.reader_client.get(f"/api/events/{event_id}/reminders")
    assert read.status_code == 200 and SECRET not in read.text
    assert (await put_reminders(p.outsider_client, event_id, [10], version=1)).status_code == 404
    clock.set(FIRST - timedelta(minutes=10))
    assert sorted(f.outcome for f in await fire_due(session, clock)) == ["sent", "sent"]
    assert [n.occurs_at for n in await reminded(session, p.reader)] == [FIRST]
    [entry] = await _entries(p.reader_client)
    shown = entry["calendar_event"]
    assert shown["redacted"] is True and shown["title"] is None
    assert shown["occurs_at"] is not None
    assert SECRET not in json.dumps(entry)
    [own] = await _entries(p.organiser_client)
    assert own["calendar_event"]["redacted"] is False
    assert SECRET in own["calendar_event"]["title"]
    payloads = await session.scalars(
        select(EventOutbox.payload).where(EventOutbox.type == "notification.created")
    )
    announced = list(payloads.all())
    assert len(announced) == 2
    assert SECRET not in json.dumps(announced)
