"""The private event on the feed path (plan M10 review focus 2, task 8a): a reader of
its calendar whose feed shows it gets its times and "busy" alone, under a UID made for
that feed (stable across fetches, another feed's and her export's differ, never the
real one); without HERD_SECRET_KEY it is left out, never a plain copy. Its organiser's
feed carries it in full; an outsider's feed and an admin's (who reads no space of it)
do not hold it at all: feeds follow the lists' rule, never admin power."""

import re
from typing import Any

from httpx import AsyncClient

from app.core.config import get_settings
from app.modules.users.models import User
from tests.factories_calendar import SECRET, PrivateEvent
from tests.factories_feeds import feeds_on, fetch, new_feed, unfolded

BUSY_UID = re.compile(r"^UID:([0-9a-f]{32}@busy\.invalid)\r?$", re.M)


async def _text(client: AsyncClient, feed: dict[str, Any]) -> str:
    got = await fetch(client, feed["id"], feed["secret"])
    assert got.status_code == 200, got.text
    return unfolded(got)


async def test_a_private_event_is_only_busy_on_every_path(
    private_event: PrivateEvent,
    secret_key: None,
    owner: AsyncClient,
    client: AsyncClient,
    owner_user: User,
    monkeypatch: Any,
) -> None:
    p = private_event
    await feeds_on(owner)
    calendar_id = p.calendar["id"]
    feed = await new_feed(p.reader_client, calendar_id=calendar_id)
    text = await _text(client, feed)
    assert SECRET not in text and p.event["uid"] not in text
    [uid] = BUSY_UID.findall(text)
    assert "CLASS:PRIVATE" in text and "SUMMARY" not in text and "ORGANIZER" not in text
    assert "RRULE:FREQ=WEEKLY;COUNT=4" in text  # its times
    assert BUSY_UID.findall(await _text(client, feed)) == [uid]  # stable for this feed
    second = await new_feed(p.reader_client, calendar_id=calendar_id)
    assert BUSY_UID.findall(await _text(client, second)) not in ([uid], [])
    export = await p.reader_client.get(f"/api/calendars/{calendar_id}/export.ics")
    assert uid not in export.text  # her export's opaque UID is another
    mine = await _text(client, await new_feed(p.reader_client))
    assert "VEVENT" not in mine  # she neither organises nor is invited

    full = await _text(client, await new_feed(p.organiser_client, calendar_id=calendar_id))
    assert f"{SECRET}-Titel" in full and p.event["uid"] in full
    assert f"{SECRET}-Titel" in await _text(client, await new_feed(p.organiser_client))

    refused = await p.outsider_client.post("/api/calendar/feeds", json={"calendar_id": calendar_id})
    assert refused.status_code == 404
    assert "VEVENT" not in await _text(client, await new_feed(p.outsider_client))
    admins = await _text(client, await new_feed(owner))
    assert SECRET not in admins and "VEVENT" not in admins

    monkeypatch.setattr(get_settings(), "secret_key", None)
    keyless = await _text(client, feed)
    assert SECRET not in keyless and "VEVENT" not in keyless  # left out, never plain
