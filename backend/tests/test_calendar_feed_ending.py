"""Feeds that end without their person (plan M10 decision 11, review task 8a): switching
the organisation's feeds off ends every live feed, so no leaked token comes back with
the switch; deactivating a person ends hers. Each is audited once as
`calendar_feed.ended`, ids and counts only, at the time of the service's clock. A
switch turned off while a new feed's code is checked refuses the feed."""

from datetime import UTC, datetime
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.users.models import User
from app.modules.users.service import UserService
from tests.factories_calendar import actor_of
from tests.factories_feeds import FEEDS, feeds_on, new_feed
from tests.support.clock import SettableClock

AT = datetime(2026, 12, 1, 8, 30, tzinfo=UTC)


async def _ended(session: AsyncSession) -> list[tuple[str, Any, Any]]:
    stmt = select(AuditLog).where(AuditLog.action == "calendar_feed.ended")
    entries = (await session.scalars(stmt.order_by(AuditLog.created_at))).all()
    return [(e.target_type, e.target_id, e.details) for e in entries]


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
