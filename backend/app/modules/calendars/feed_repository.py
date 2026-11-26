"""SQL for calendar feeds (plan M10 task 8a). Everything is scoped by the organisation
except `lookup`, which finds a feed by its id before anyone's organisation is known
(a fetch carries no session); what it finds carries its organisation, and everything
after it is scoped by that."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, and_, false, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.models import CalendarSetting
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class Looked:
    """A feed with what decides whether it may be fetched now, from one statement: its
    person's activity and role and the organisation's feeds switch."""

    feed: CalendarFeed
    is_active: bool
    system_role: SystemRole
    feeds_enabled: bool


class FeedRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def lookup(self, feed_id: uuid.UUID) -> Looked | None:
        stmt = (
            select(
                CalendarFeed,
                User.is_active,
                User.system_role,
                func.coalesce(CalendarSetting.feeds_enabled, false()),
            )
            .join(User, and_(User.id == CalendarFeed.user_id, User.org_id == CalendarFeed.org_id))
            .outerjoin(CalendarSetting, CalendarSetting.org_id == CalendarFeed.org_id)
            .where(CalendarFeed.id == feed_id)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        feed, active, role, enabled = row
        return Looked(feed, bool(active), SystemRole(role), bool(enabled))

    async def touch(self, org_id: uuid.UUID, feed_id: uuid.UUID, minute: datetime) -> None:
        """`last_used_at` to `minute`, unless it is there already (or later)."""
        await self.session.execute(
            update(CalendarFeed)
            .where(
                CalendarFeed.org_id == org_id,
                CalendarFeed.id == feed_id,
                or_(CalendarFeed.last_used_at.is_(None), CalendarFeed.last_used_at < minute),
            )
            .values(last_used_at=minute)
        )

    async def add(self, feed: CalendarFeed) -> CalendarFeed:
        self.session.add(feed)
        await self.session.flush()
        return feed

    async def count_live(self, org_id: uuid.UUID, user_id: uuid.UUID) -> int:
        """The person's feeds that are not revoked."""
        stmt = select(func.count()).where(
            CalendarFeed.org_id == org_id,
            CalendarFeed.user_id == user_id,
            CalendarFeed.revoked_at.is_(None),
        )
        return int(await self.session.scalar(stmt) or 0)

    async def own(
        self, org_id: uuid.UUID, user_id: uuid.UUID, feed_id: uuid.UUID
    ) -> CalendarFeed | None:
        stmt = select(CalendarFeed).where(
            CalendarFeed.org_id == org_id,
            CalendarFeed.user_id == user_id,
            CalendarFeed.id == feed_id,
        )
        return await self.session.scalar(stmt)

    async def own_page(
        self, org_id: uuid.UUID, user_id: uuid.UUID, before: uuid.UUID | None, limit: int
    ) -> list[CalendarFeed]:
        """The person's feeds, revoked ones too, newest first."""
        stmt = select(CalendarFeed).where(
            CalendarFeed.org_id == org_id, CalendarFeed.user_id == user_id
        )
        if before is not None:
            stmt = stmt.where(CalendarFeed.id < before)
        stmt = stmt.order_by(CalendarFeed.id.desc()).limit(limit)
        return list((await self.session.scalars(stmt)).all())

    async def revoke(self, org_id: uuid.UUID, feed_id: uuid.UUID, now: datetime) -> bool:
        """Revoke it unless it was revoked before: whether this call did."""
        stmt = (
            update(CalendarFeed)
            .where(
                CalendarFeed.org_id == org_id,
                CalendarFeed.id == feed_id,
                CalendarFeed.revoked_at.is_(None),
            )
            .values(revoked_at=now)
            .returning(CalendarFeed.id)
        )
        return (await self.session.scalar(stmt)) is not None

    async def revoke_of_user(
        self, org_id: uuid.UUID, user_id: uuid.UUID, now: datetime
    ) -> list[uuid.UUID]:
        """Revoke every feed of the person not yet revoked: the ones this call did."""
        return await self._revoke(
            now, CalendarFeed.org_id == org_id, CalendarFeed.user_id == user_id
        )

    async def revoke_of_calendar(
        self, org_id: uuid.UUID, calendar_id: uuid.UUID, now: datetime
    ) -> list[uuid.UUID]:
        """Revoke every live feed of the calendar: the ones this call did."""
        return await self._revoke(
            now, CalendarFeed.org_id == org_id, CalendarFeed.calendar_id == calendar_id
        )

    async def revoke_all(self, org_id: uuid.UUID, now: datetime) -> int:
        """Revoke every feed of the organisation not yet revoked: how many this call did."""
        return len(await self._revoke(now, CalendarFeed.org_id == org_id))

    async def _revoke(self, now: datetime, *where: ColumnElement[bool]) -> list[uuid.UUID]:
        """The live feeds matching `where`, locked in id order first, then revoked: two
        such calls (switching feeds off, deactivating a person) never each hold a row
        the other waits for (module review M10a, B-7)."""
        locked = (
            select(CalendarFeed.id)
            .where(*where, CalendarFeed.revoked_at.is_(None))
            .order_by(CalendarFeed.id)
            .with_for_update()
        )
        ids = list((await self.session.scalars(locked)).all())
        if not ids:
            return []
        stmt = (
            update(CalendarFeed)
            .where(CalendarFeed.id.in_(ids), CalendarFeed.revoked_at.is_(None))
            .values(revoked_at=now)
            .returning(CalendarFeed.id)
        )
        return list((await self.session.scalars(stmt)).all())
