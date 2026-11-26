"""Feeds that end without their person (plan M10 decision 11, review task 8a): switching
the organisation's feeds off ends every live feed, so no leaked token comes back with
the switch; deactivating a person ends hers. Each is audited once as
`calendar_feed.ended`, ids and counts only, at the time of the service's clock. A
switch turned off while a new feed's code is checked refuses the feed."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.calendars import feeds
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.feed_repository import FeedRepository
from app.modules.calendars.models import Calendar
from app.modules.calendars.setting_repository import CalendarSettingRepository
from app.modules.users.models import User
from app.modules.users.schemas import UserUpdate
from app.modules.users.service import UserService
from tests.factories import MakeUser
from tests.factories_calendar import actor_of, logged_in, new_calendar
from tests.factories_feeds import FEEDS, SETTINGS, feeds_on, fetch, new_feed
from tests.factories_overlays import sent
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

AT = datetime(2026, 12, 1, 8, 30, tzinfo=UTC)


async def _ended(session: AsyncSession) -> list[tuple[str, Any, Any]]:
    stmt = select(AuditLog).where(AuditLog.action == "calendar_feed.ended")
    entries = (await session.scalars(stmt.order_by(AuditLog.created_at))).all()
    return [(e.target_type, e.target_id, e.details) for e in entries]


async def test_switching_feeds_off_ends_every_live_feed(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    owner_user: User,
    make_user: MakeUser,
    make_client: Any,
    client: AsyncClient,
) -> None:
    await feeds_on(owner)
    other = await logged_in(make_client, await make_user())
    mine, theirs, gone = (
        await new_feed(member_client),
        await new_feed(other),
        await new_feed(other),
    )
    assert (await other.delete(f"{FEEDS}/{gone['id']}")).status_code == 204
    version = (await owner.get(SETTINGS)).json()["version"]
    r = await owner.put(SETTINGS, json={"sync_enabled": True, "version": version})
    assert r.status_code == 200, r.text
    assert await _ended(session) == []  # the other switch ends nothing

    await feeds_on(owner, False)
    assert await _ended(session) == [
        ("organization", owner_user.org_id, {"reason": "feeds_disabled", "count": 2})
    ]
    for made in (mine, theirs):
        row = await session.get(CalendarFeed, made["id"], populate_existing=True)
        assert row is not None and row.revoked_at is not None
    [listed] = (await member_client.get(FEEDS)).json()["items"]  # still listed, ended
    assert listed["revoked_at"] is not None

    await feeds_on(owner)  # the switch returns, the tokens do not
    for made in (mine, theirs):
        assert (await fetch(client, made["id"], made["secret"])).status_code == 401
    await feeds_on(owner, False)
    assert len(await _ended(session)) == 1  # nothing live left: no second entry


async def test_deactivating_a_person_ends_her_feeds_audited_at_the_clock(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    owner_user: User,
) -> None:
    await feeds_on(owner)
    made = [await new_feed(member_client) for _ in range(2)]
    gone = await new_feed(member_client)
    assert (await member_client.delete(f"{FEEDS}/{gone['id']}")).status_code == 204
    users = UserService(session, clock=SettableClock(AT))
    await users.deactivate(await actor_of(session, owner_user), member.id)
    ids = sorted(f["id"] for f in made)
    assert await _ended(session) == [
        ("user", member.id, {"reason": "user_deactivated", "count": 2, "feed_ids": ids})
    ]
    for feed in made:
        row = await session.get(CalendarFeed, feed["id"], populate_existing=True)
        assert row is not None and row.revoked_at == AT
    await users.deactivate(await actor_of(session, owner_user), member.id)  # again
    assert len(await _ended(session)) == 1


async def test_a_switch_turned_off_while_the_code_is_checked_refuses_the_feed(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    owner_user: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await feeds_on(owner)
    checked = feeds.require_second_factor

    async def _meanwhile(*args: Any) -> None:
        await checked(*args)
        row = await CalendarSettingRepository(session, owner_user.org_id).lock()
        row.feeds_enabled = False  # committed by another admin while the code was checked
        await session.flush()

    monkeypatch.setattr(feeds, "require_second_factor", _meanwhile)
    refused = await member_client.post(FEEDS, json={})
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    assert (await session.scalars(select(CalendarFeed))).all() == []


async def test_making_a_person_a_guest_ends_her_feeds_audited_at_the_clock(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    owner_user: User,
) -> None:
    """Module review M10a, B-4: a guest has no `calendar.feed`; her feeds end for good,
    as on deactivation, so her role coming back brings no token back."""
    await feeds_on(owner)
    made = await new_feed(member_client)
    users = UserService(session, clock=SettableClock(AT))
    actor = await actor_of(session, owner_user)
    promoted = await users.update(actor, member.id, UserUpdate(system_role="admin"), member.version)
    assert await _ended(session) == []  # another role keeps the right: nothing ends

    await users.update(actor, member.id, UserUpdate(system_role="guest"), promoted.version)
    assert await _ended(session) == [
        ("user", member.id, {"reason": "role_guest", "count": 1, "feed_ids": [made["id"]]})
    ]
    row = await session.get(CalendarFeed, made["id"], populate_existing=True)
    assert row is not None and row.revoked_at == AT


@pytest.mark.parametrize("ending", ["person", "organisation"])
async def test_ending_feeds_locks_them_in_id_order_first(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    owner_user: User,
    ending: str,
) -> None:
    """Module review M10a, B-7: switching feeds off and deactivating a person both
    revoke many feed rows; each locks its rows in id order before it writes them, so
    the two never hold one row each while waiting for the other's."""
    await feeds_on(owner)
    for _ in range(2):
        await new_feed(member_client)
    repo = FeedRepository(session)
    with sent(session) as statements:
        if ending == "person":
            await repo.revoke_of_user(owner_user.org_id, member.id, AT)
        else:
            await repo.revoke_all(owner_user.org_id, AT)
    touching = [s for s in statements if "calendar_feed" in s]
    assert "ORDER BY calendar_feed.id" in touching[0] and "FOR UPDATE" in touching[0]
    assert touching[1].lstrip().startswith("UPDATE calendar_feed")


async def test_archiving_a_calendar_ends_its_feeds(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
) -> None:
    """Module review M10a (nit): a feed of an archived calendar answers an empty file
    and counts toward the person's ten; archiving ends it, audited as for the switch."""
    await feeds_on(owner)
    team = await make_space("team", members=[(member, "moderator")])
    made = await new_calendar(member_client, team.id)
    ended, kept = (
        await new_feed(member_client, calendar_id=made["id"]),
        await new_feed(member_client),
    )
    r = await member_client.delete(
        f"/api/calendars/{made['id']}", params={"version": made["version"]}
    )
    assert r.status_code == 204, r.text
    assert await _ended(session) == [
        ("calendar", uuid.UUID(made["id"]), {"reason": "calendar_archived", "count": 1})
    ]
    rows = {
        feed["id"]: await session.get(CalendarFeed, feed["id"], populate_existing=True)
        for feed in (ended, kept)
    }
    assert [(row is not None and row.revoked_at is not None) for row in rows.values()] == [
        True,
        False,
    ]


async def test_a_calendar_archived_while_the_code_is_checked_refuses_its_feed(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await feeds_on(owner)
    team = await make_space("team", members=[(member, "moderator")])
    made = await new_calendar(member_client, team.id)
    checked = feeds.require_second_factor

    async def _meanwhile(*args: Any) -> None:
        await checked(*args)
        row = await session.get(Calendar, uuid.UUID(made["id"]))
        assert row is not None
        row.archived_at = AT  # archived by a moderator while the code was checked
        await session.flush()

    monkeypatch.setattr(feeds, "require_second_factor", _meanwhile)
    refused = await member_client.post(FEEDS, json={"calendar_id": made["id"]})
    assert (refused.status_code, refused.json()["error"]["code"]) == (404, "calendar.not_found")
    assert (await session.scalars(select(CalendarFeed))).all() == []
