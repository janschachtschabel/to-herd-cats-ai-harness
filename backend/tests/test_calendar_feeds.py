"""Making, listing and revoking calendar feeds (plan M10 task 8a, decision 11, I16): a
feed token is an access token. Making one needs `calendar.feed` (the organisation's
feeds switch, off by default and audited), the second factor of a person who has one,
and a calendar the person lists; at most ten per person; only the token's hash is
stored and its clear text shown once."""

import hashlib
import uuid

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.calendars.feed_models import MAX_FEEDS_PER_PERSON, CalendarFeed
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar
from tests.factories_feeds import FEEDS, SETTINGS, feeds_on, fetch, new_feed
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.factories_totp import enroll
from tests.support.clock import SettableClock


async def _permissions(client: AsyncClient) -> set[str]:
    return set((await client.get("/api/auth/me")).json()["permissions"])


async def _count(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(CalendarFeed)) or 0)


async def test_feeds_exist_only_while_the_switch_is_on(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    guest_client: AsyncClient,
    owner_user: User,
) -> None:
    for client in (owner, member_client, guest_client):
        assert "calendar.feed" not in await _permissions(client)  # off by default
    refused = await member_client.post(FEEDS, json={})
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    r = await member_client.put(SETTINGS, json={"feeds_enabled": True, "version": 1})
    assert r.status_code == 403  # the switch is the admins'

    r = await owner.put(SETTINGS, json={"feeds_enabled": True, "version": 1})
    assert r.status_code == 200, r.text
    assert r.json() == {"sync_enabled": False, "feeds_enabled": True, "version": 2}
    assert "calendar.feed" in await _permissions(member_client)
    assert "calendar.feed" not in await _permissions(guest_client)  # guests never
    assert "calendar.sync" not in await _permissions(member_client)  # the other stays
    made = await new_feed(member_client)
    assert (await fetch(member_client, made["id"], made["secret"])).status_code == 200

    await feeds_on(owner, False)
    assert "calendar.feed" not in await _permissions(member_client)
    assert (await member_client.post(FEEDS, json={})).status_code == 403
    off = await fetch(member_client, made["id"], made["secret"])
    assert off.status_code == 401 and off.content == b""
    entries = (
        await session.scalars(
            select(AuditLog)
            .where(AuditLog.action == "calendar.settings_set")
            .order_by(AuditLog.created_at)
        )
    ).all()
    assert [(e.target_id, e.details) for e in entries] == [
        (owner_user.org_id, {"feeds_enabled": {"from": False, "to": True}}),
        (owner_user.org_id, {"feeds_enabled": {"from": True, "to": False}}),
    ]


async def test_only_the_hash_is_stored(
    session: AsyncSession, owner: AsyncClient, member_client: AsyncClient, secret_key: None
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client, busy_only=True)
    secret = made.pop("secret")
    assert secret.startswith("herd_cal_") and len(secret) > 40
    assert made["calendar_id"] is None and made["busy_only"] is True
    assert made["last_used_at"] is None and made["revoked_at"] is None
    row = (await session.scalars(select(CalendarFeed))).one()
    assert row.token_hash == hashlib.sha256(secret.encode()).digest()
    listed = (await member_client.get(FEEDS)).json()
    assert listed == {"items": [made], "next_cursor": None}  # never the clear text again
    audit = (
        await session.scalars(select(AuditLog).where(AuditLog.action == "calendar_feed.created"))
    ).one()
    assert audit.target_id == row.id
    assert secret not in str(audit.details) and audit.details == {
        "calendar_id": None,
        "busy_only": True,
    }


async def test_creating_a_feed_needs_the_second_factor(
    session: AsyncSession, owner: AsyncClient, totp_time: SettableClock
) -> None:
    await feeds_on(owner)
    enrolled = await enroll(owner, totp_time)
    missing = await owner.post(FEEDS, json={})
    assert (missing.status_code, missing.json()["error"]["code"]) == (
        403,
        "auth.second_factor_required",
    )
    wrong = await owner.post(FEEDS, json={"second_factor_code": "000000"})
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (
        422,
        "auth.second_factor_invalid",
    )
    assert await _count(session) == 0
    made = await new_feed(owner, second_factor_code=enrolled.next_code())
    assert made["secret"].startswith("herd_cal_")


async def test_a_feed_names_only_a_calendar_its_person_lists(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_user: MakeUser,
    make_space: MakeSpace,
    make_client,  # type: ignore[no-untyped-def]
    session: AsyncSession,
) -> None:
    await feeds_on(owner)
    other = await make_user()
    team = await make_space("team", members=[(member, "viewer"), (other, "moderator")])
    theirs = await make_space("team", members=[(other, "moderator")])
    other_client = await logged_in(make_client, other)
    ours = await new_calendar(other_client, team.id, "Team")
    hidden = await new_calendar(other_client, theirs.id, "Geheim")
    made = await new_feed(member_client, calendar_id=ours["id"])
    assert made["calendar_id"] == ours["id"]
    for unknown in (hidden["id"], str(uuid.uuid4())):
        r = await member_client.post(FEEDS, json={"calendar_id": unknown})
        assert (r.status_code, r.json()["error"]["code"]) == (404, "calendar.not_found")
    # An admin's feed holds only calendars of spaces she belongs to (C1).
    r = await owner.post(FEEDS, json={"calendar_id": hidden["id"]})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "calendar.not_found")
    mine = await personal_space_of(session, member)
    own = await new_calendar(member_client, mine.id, "Privat")
    assert (await new_feed(member_client, calendar_id=own["id"]))["calendar_id"] == own["id"]


async def test_more_than_ten_feeds_are_refused(
    owner: AsyncClient, member_client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = [await new_feed(member_client) for _ in range(MAX_FEEDS_PER_PERSON)]
    r = await member_client.post(FEEDS, json={})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "calendar.feed_limit")
    assert (await new_feed(owner))["id"]  # another person's feeds are her own
    gone = await member_client.delete(f"{FEEDS}/{made[0]['id']}")
    assert gone.status_code == 204
    assert (await new_feed(member_client))["id"]  # a revoked feed no longer counts


async def test_revoking_a_feed_ends_it_once_and_only_ones_own(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    guest_client: AsyncClient,
) -> None:
    await feeds_on(owner)
    made = await new_feed(member_client)
    for stranger in (owner, guest_client):
        r = await stranger.delete(f"{FEEDS}/{made['id']}")
        assert (r.status_code, r.json()["error"]["code"]) == (404, "calendar.feed_not_found")
    assert (await fetch(member_client, made["id"], made["secret"])).status_code == 200
    for _ in range(2):  # idempotent
        assert (await member_client.delete(f"{FEEDS}/{made['id']}")).status_code == 204
    assert (await fetch(member_client, made["id"], made["secret"])).status_code == 401
    [listed] = (await member_client.get(FEEDS)).json()["items"]
    assert listed["revoked_at"] is not None and listed["last_used_at"] is not None
    revoked = (
        await session.scalars(select(AuditLog).where(AuditLog.action == "calendar_feed.revoked"))
    ).all()
    assert len(revoked) == 1


async def test_the_list_is_paged_newest_first(
    owner: AsyncClient, member_client: AsyncClient
) -> None:
    await feeds_on(owner)
    made = [(await new_feed(member_client))["id"] for _ in range(3)]
    first = (await member_client.get(FEEDS, params={"limit": 2})).json()
    assert [f["id"] for f in first["items"]] == made[:0:-1]
    rest = await member_client.get(FEEDS, params={"limit": 2, "cursor": first["next_cursor"]})
    assert [f["id"] for f in rest.json()["items"]] == made[:1]
    assert rest.json()["next_cursor"] is None
    assert (await owner.get(FEEDS)).json()["items"] == []


async def test_a_busy_only_feed_needs_the_secret_key(
    owner: AsyncClient,
    member_client: AsyncClient,
    client: AsyncClient,
    secret_key: None,
    monkeypatch,  # type: ignore[no-untyped-def]
) -> None:
    await feeds_on(owner)
    busy = await new_feed(member_client, busy_only=True)
    monkeypatch.setattr(get_settings(), "secret_key", None)
    r = await member_client.post(FEEDS, json={"busy_only": True})
    assert (r.status_code, r.json()["error"]["code"]) == (503, "calendar.secret_key_missing")
    plain = await new_feed(member_client)
    assert plain["busy_only"] is False
    # The key gone later: a server error (clients keep their last copy), never an
    # empty file that drops every block (review R8a-6); only after the token matched.
    gone = await fetch(client, busy["id"], busy["secret"])
    assert (gone.status_code, gone.json()["error"]["code"]) == (503, "calendar.secret_key_missing")
    assert (await fetch(client, busy["id"], "herd_cal_guess")).status_code == 401
    assert (await fetch(client, plain["id"], plain["secret"])).status_code == 200
