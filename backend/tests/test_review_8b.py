"""Review of M10 task 8b (calendar subscriptions): each test proves one finding of
`.superpowers/sdd/m10/review-task-8b.md` and fails until it is fixed."""

import gzip

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.calendars.subscription_fetch import FetchFailed, fetch
from app.modules.calendars.subscription_models import CalendarSubscription
from tests.factories_ical import ics, vevent
from tests.factories_subscriptions_api import Moderated, live_rows, mirrored, subscribe
from tests.support.ics_stub import Answer, IcsStub

ICS = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//t//t//EN\r\nEND:VCALENDAR\r\n"
A = vevent("a@example.com", "SUMMARY:A", start="20261123T090000")
B = vevent("b@example.com", "SUMMARY:B", start="20261125T100000")


async def test_bytes_after_the_packed_stream_count_against_the_limit(
    ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R8b-1: after a gzip member ends, every further raw byte goes to zlib's
    `unused_data` (kept in memory, never counted): a host streams without bound
    until the 90 s are over, far past `HERD_CALENDAR_IMPORT_MAX_BYTES`."""
    monkeypatch.setattr(get_settings(), "calendar_import_max_bytes", 4096)
    body = gzip.compress(ICS) + b"\0" * 3_000_000  # 3 MB behind a 65-byte calendar
    ics_egress.state.serve("/t.ics", Answer(body=body, headers={"content-encoding": "gzip"}))
    with pytest.raises(FetchFailed) as failed:
        await fetch(ics_egress.url("/t.ics"), etag=None, settings=get_settings())
    assert failed.value.code in ("subscription.too_large", "subscription.encoding")


async def test_an_event_the_reader_skips_keeps_its_stored_row(
    moderated: Moderated, session: AsyncSession
) -> None:
    """R8b-2: the file still holds the UID, but the reader leaves the event out (here
    a rule we do not support): the mirror takes the UID for gone and deletes the
    stored event, though it only deletes "when the file was read whole"."""
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(A, B))
    unread = vevent("b@example.com", "SUMMARY:B", "RRULE:FREQ=HOURLY", start="20261125T100000")
    again = await mirrored(session, made["id"], ics(A, unread))
    assert again.result.skipped == {"ical.rrule_unsupported": 1}
    uids = [row.uid for row in await live_rows(session, made["calendar_id"])]
    assert uids == ["a@example.com", "b@example.com"]
    assert again.removed == 0


async def test_archiving_a_subscription_calendar_leaves_no_address_behind(
    moderated: Moderated, session: AsyncSession
) -> None:
    """R8b-3: `DELETE /api/calendars/{id}` archives a subscription's calendar and
    leaves its subscription: unreachable (404 by id, in no list), never fetched and
    never deleted, its address (often a secret) stored for good."""
    made = await subscribe(moderated.client, moderated.space.id)
    listed = (await moderated.client.get("/api/calendars")).json()["items"]
    [calendar] = [c for c in listed if c["id"] == made["calendar_id"]]
    r = await moderated.client.delete(
        f"/api/calendars/{calendar['id']}", params={"version": calendar["version"]}
    )
    kept = await session.scalar(select(func.count()).select_from(CalendarSubscription))
    # either the calendar route refuses (the subscription route removes it) or the
    # subscription goes with the calendar
    assert r.status_code == 409 or (r.status_code == 204 and kept == 0)


async def test_a_host_longer_than_the_column_is_refused_not_a_500(moderated: Moderated) -> None:
    """R8b-4: `normalise` admits a host of up to 2,040 characters; `host` holds 255."""
    url = "https://" + ".".join(["a" * 60] * 6) + "/x.ics"  # a 365-character host
    r = await moderated.client.post(
        f"/api/spaces/{moderated.space.id}/calendar-subscriptions", json={"url": url, "name": "x"}
    )
    assert (r.status_code, r.json()["error"]["code"]) == (422, "subscription.url_invalid")
