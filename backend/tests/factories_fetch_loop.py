"""The fetch loop's fixtures (plan M10 task 8b): a team space of the real database's
owner (admin, so a moderator) with its member as viewer, and subscriptions in it to
the https stub's addresses, committed."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscriptions import NewSubscription, SubscriptionService
from app.modules.spaces.models import SpaceKind
from app.modules.spaces.repository import SpaceRepository
from app.modules.spaces.service import SpaceService
from app.modules.users.models import User
from tests.factories_calendar import actor_of
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.ics_stub import IcsStub

T0 = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)


@dataclass
class Team:
    space_id: uuid.UUID
    owner_id: uuid.UUID
    member_id: uuid.UUID


async def team(real_db: RealDb) -> Team:
    async with real_db.database.session_factory() as session:
        people = {
            u.email: u
            for u in await session.scalars(
                select(User).where(User.email.in_([real_db.owner_email, real_db.member_email]))
            )
        }
        owner, member = people[real_db.owner_email], people[real_db.member_email]
        space = await SpaceService(session).create(
            await actor_of(session, owner), SpaceKind.TEAM, "Abos"
        )
        await SpaceRepository(session).set_member(
            space.id, Principal.user(member.id), SpaceRole.VIEWER
        )
        await session.commit()
        return Team(space.id, owner.id, member.id)


async def subscribed(
    real_db: RealDb, at: Team, stub: IcsStub, path: str, clock: SettableClock
) -> CalendarSubscription:
    """A subscription due at the clock's time (committed)."""
    async with real_db.database.session_factory() as session:
        owner = await session.get(User, at.owner_id)
        assert owner is not None
        made = await SubscriptionService(session, clock).create(
            await actor_of(session, owner), at.space_id, NewSubscription(stub.url(path), path)
        )
        await session.commit()
        return made


async def row_of(real_db: RealDb, subscription_id: uuid.UUID) -> CalendarSubscription:
    async with real_db.database.session_factory() as session:
        row = await session.get(CalendarSubscription, subscription_id)
        assert row is not None
        return row
