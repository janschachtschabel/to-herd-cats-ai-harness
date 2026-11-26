"""Calendar subscriptions through the API (plan M10 task 8b): `calendar.moderate`, the
address stored `enc:` and shown only by its host, `version` → 409, pausing, resuming,
fetching now and removing (the calendar archived)."""

from datetime import timedelta
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.core.clock import SYSTEM_CLOCK
from app.core.config import get_settings
from app.modules.ai.secret_rotation import RotationFailed, rotate_secrets
from app.modules.audit.models import AuditLog
from app.modules.calendars.subscription_models import CalendarSubscription
from tests.factories import MakeUser
from tests.factories_calendar import logged_in
from tests.factories_subscriptions_api import ADDRESS, Moderated, subscribe

BASE = "/api/calendar-subscriptions"


def _code(r: Any) -> tuple[int, str]:
    return r.status_code, r.json()["error"]["code"]


async def _row(session: AsyncSession, subscription_id: object) -> CalendarSubscription:
    stmt = (
        select(CalendarSubscription)
        .where(CalendarSubscription.id == subscription_id)
        .execution_options(populate_existing=True)
    )
    row = await session.scalar(stmt)
    assert row is not None
    return row


async def test_the_address_is_stored_encrypted_and_shown_as_host_only(
    moderated: Moderated, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = await subscribe(moderated.client, moderated.space.id, "webcal://ICS.test:443/team.ics")
    assert made["host"] == "ics.test" and made["failures"] == 0 and made["fetched_at"] is None
    row = await _row(session, made["id"])
    assert row.url_ref.startswith("enc:") and "team.ics" not in row.url_ref
    assert secrets.resolve(row.url_ref).get_secret_value() == "https://ics.test/team.ics"

    secret = await subscribe(moderated.client, moderated.space.id, ADDRESS, "Mit Token")
    listed = await moderated.client.get(f"/api/spaces/{moderated.space.id}/calendar-subscriptions")
    one = await moderated.client.get(f"{BASE}/{secret['id']}")
    audits = (await session.scalars(select(AuditLog.details))).all()
    for text in (listed.text, one.text, str(audits)):
        assert "Geheimnis123" not in text and "feiertage" not in text
    assert [s["id"] for s in listed.json()["items"]] == sorted([made["id"], secret["id"]])

    monkeypatch.setattr(get_settings(), "secret_key", None)
    r = await moderated.client.post(
        f"/api/spaces/{moderated.space.id}/calendar-subscriptions",
        json={"url": ADDRESS, "name": "Ohne Schlüssel"},
    )
    assert _code(r) == (422, "secrets.key_missing")


@pytest.mark.parametrize(
    ("url", "code"),
    [
        ("http://ics.test/a.ics", "subscription.url_not_https"),
        ("ftp://ics.test/a.ics", "subscription.url_not_https"),
        ("https://anna:pw@ics.test/a.ics", "subscription.url_credentials"),
        ("https://10.1.2.3/a.ics", "subscription.url_private"),
        ("https://localhost/a.ics", "subscription.url_private"),
        ("https://ics.test/a b.ics", "subscription.url_invalid"),
    ],
)
async def test_an_address_is_checked_before_anything_is_stored(
    moderated: Moderated, session: AsyncSession, url: str, code: str
) -> None:
    r = await moderated.client.post(
        f"/api/spaces/{moderated.space.id}/calendar-subscriptions",
        json={"url": url, "name": "Falsch"},
    )
    assert _code(r) == (422, code)
    assert (await session.scalars(select(CalendarSubscription))).all() == []


async def test_rotation_reencrypts_subscription_addresses(
    moderated: Moderated, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    row = await _row(session, made["id"])
    old = row.url_ref
    monkeypatch.setattr(get_settings(), "secret_key_previous", get_settings().secret_key)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))
    assert await rotate_secrets(session) == 1
    assert row.url_ref != old
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    assert secrets.resolve(row.url_ref).get_secret_value() == ADDRESS
    row.url_ref = old  # under a key no longer known
    await session.flush()
    with pytest.raises(RotationFailed) as caught:
        await rotate_secrets(session)
    assert (caught.value.table, caught.value.row_id) == ("calendar_subscription", row.id)


async def test_updating_a_subscription_with_a_stale_version_answers_409(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    row = await _row(session, made["id"])
    row.etag, row.failures, row.last_code = '"v1"', 2, "subscription.http_500"
    row.body_sha256 = bytes(32)
    row.next_fetch_at += timedelta(hours=1)
    await session.flush()

    moved = await moderated.client.patch(
        f"{BASE}/{made['id']}", json={"url": "https://other.test/neu.ics", "version": 1}
    )
    assert moved.status_code == 200, moved.text
    out = moved.json()
    assert (out["host"], out["version"], out["failures"], out["last_code"]) == (
        "other.test",
        2,
        0,
        None,
    )
    row = await _row(session, made["id"])
    assert row.etag is None and row.next_fetch_at <= SYSTEM_CLOCK.now()  # due at once
    assert row.body_sha256 is None  # the new address's file is read (review M10a, B-6)
    stale = await moderated.client.patch(
        f"{BASE}/{made['id']}", json={"paused": True, "version": 1}
    )
    assert _code(stale) == (409, "subscription.version_conflict")
    assert stale.json()["error"]["details"]["current_version"] == 2
    same = await moderated.client.patch(
        f"{BASE}/{made['id']}", json={"url": "https://other.test/neu.ics", "version": 2}
    )
    assert same.json()["version"] == 2  # nothing changed, nothing counted
    gone = await moderated.client.delete(f"{BASE}/{made['id']}", params={"version": 1})
    assert _code(gone) == (409, "subscription.version_conflict")
    nulled = await moderated.client.patch(f"{BASE}/{made['id']}", json={"url": None, "version": 2})
    assert nulled.status_code == 422

    changes = (
        await session.scalars(
            select(AuditLog.details).where(AuditLog.action == "calendar.subscription_changed")
        )
    ).all()
    assert [d["fields"] for d in changes] == [["url"]]


async def test_pausing_resuming_and_fetching_now(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    paused = await moderated.client.patch(
        f"{BASE}/{made['id']}", json={"paused": True, "version": 1}
    )
    assert paused.json()["paused_at"] is not None and paused.json()["version"] == 2
    row = await _row(session, made["id"])
    row.failures, row.last_code = 5, "subscription.timeout"
    await session.flush()
    resumed = await moderated.client.patch(
        f"{BASE}/{made['id']}", json={"paused": False, "version": 2}
    )
    assert (resumed.json()["paused_at"], resumed.json()["failures"]) == (None, 0)

    row = await _row(session, made["id"])
    row.paused_at, row.failures = SYSTEM_CLOCK.now(), 5
    row.next_fetch_at += timedelta(days=1)
    await session.flush()
    now = await moderated.client.post(f"{BASE}/{made['id']}/fetch")
    assert now.status_code == 202, now.text
    out = now.json()
    assert (out["paused_at"], out["failures"], out["last_code"], out["version"]) == (
        None,
        0,
        None,
        4,
    )
    assert (await _row(session, made["id"])).next_fetch_at <= SYSTEM_CLOCK.now()


async def test_only_moderators_reach_subscriptions(
    moderated: Moderated, make_client: Any, make_user: MakeUser
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    outsider = await logged_in(make_client, await make_user())
    space = f"/api/spaces/{moderated.space.id}/calendar-subscriptions"
    viewer = moderated.viewer_client
    assert _code(await viewer.get(space)) == (403, "auth.permission_denied")
    assert _code(await viewer.post(space, json={"url": ADDRESS, "name": "X"})) == (
        403,
        "auth.permission_denied",
    )
    assert _code(await viewer.get(f"{BASE}/{made['id']}")) == (403, "auth.permission_denied")
    for client in (outsider,):
        assert _code(await client.get(space)) == (404, "space.not_found")
        assert _code(await client.get(f"{BASE}/{made['id']}")) == (404, "subscription.not_found")
        r = await client.patch(f"{BASE}/{made['id']}", json={"paused": True, "version": 1})
        assert _code(r) == (404, "subscription.not_found")
        assert _code(await client.post(f"{BASE}/{made['id']}/fetch")) == (
            404,
            "subscription.not_found",
        )


async def test_removing_a_subscription_archives_its_calendar(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    r = await moderated.client.delete(f"{BASE}/{made['id']}", params={"version": 1})
    assert r.status_code == 204, r.text
    assert _code(await moderated.client.get(f"{BASE}/{made['id']}")) == (
        404,
        "subscription.not_found",
    )
    listed = (await moderated.client.get("/api/calendars")).json()["items"]
    assert made["calendar_id"] not in [c["id"] for c in listed]
    export = await moderated.client.get(f"/api/calendars/{made['calendar_id']}/export.ics")
    assert export.status_code == 404  # archived: gone for everyone
    actions = (await session.scalars(select(AuditLog.action).order_by(AuditLog.id))).all()
    assert "calendar.subscribed" in actions and "calendar.unsubscribed" in actions


async def test_archiving_the_calendar_ends_its_subscription(
    moderated: Moderated, session: AsyncSession
) -> None:
    """R8b-3: the calendar route archives a subscription's calendar and deletes the
    subscription with it (its address too), audited like removing it."""
    made = await subscribe(moderated.client, moderated.space.id)
    listed = (await moderated.client.get("/api/calendars")).json()["items"]
    [calendar] = [c for c in listed if c["id"] == made["calendar_id"]]
    r = await moderated.client.delete(
        f"/api/calendars/{calendar['id']}", params={"version": calendar["version"]}
    )
    assert r.status_code == 204, r.text
    assert (await session.scalars(select(CalendarSubscription))).all() == []
    gone = await session.scalars(
        select(AuditLog.details).where(AuditLog.action == "calendar.unsubscribed")
    )
    assert list(gone) == [{"space_id": str(moderated.space.id), "calendar_id": calendar["id"]}]


async def test_a_new_zone_makes_the_subscription_read_its_file_whole_again(
    moderated: Moderated, session: AsyncSession
) -> None:
    """R8b-7: floating times were read in the old zone, so the ETag goes and a fetch
    begun before takes nothing (`version` rises)."""
    made = await subscribe(moderated.client, moderated.space.id)
    row = await _row(session, made["id"])
    row.etag, row.body_sha256 = '"v1"', bytes(32)
    await session.flush()
    listed = (await moderated.client.get("/api/calendars")).json()["items"]
    [calendar] = [c for c in listed if c["id"] == made["calendar_id"]]
    renamed = await moderated.client.patch(
        f"/api/calendars/{calendar['id']}", json={"name": "Neu", "version": calendar["version"]}
    )
    assert renamed.status_code == 200, renamed.text
    assert ((row := await _row(session, made["id"])).etag, row.version) == ('"v1"', 1)
    r = await moderated.client.patch(
        f"/api/calendars/{calendar['id']}",
        json={"time_zone": "America/New_York", "version": renamed.json()["version"]},
    )
    assert r.status_code == 200, r.text
    row = await _row(session, made["id"])
    assert (row.etag, row.body_sha256, row.version) == (None, None, 2)
