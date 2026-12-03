"""What the calendar's gauges read (plan M10 task 21): counts and the oldest due times,
across every organisation, never a row's content (`gauges.py`)."""

from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink, LinkStatus


class CalendarGaugeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def accounts_by_state(self) -> Mapping[tuple[str, str], int]:
        """Accounts by (provider, state)."""
        rows = await self.session.execute(
            select(CalendarAccount.provider, CalendarAccount.state, func.count()).group_by(
                CalendarAccount.provider, CalendarAccount.state
            )
        )
        return {(str(p), str(s)): int(count) for p, s, count in rows.all()}

    async def links_too_large(self) -> int:
        count = await self.session.scalar(
            select(func.count())
            .select_from(CalendarLink)
            .where(CalendarLink.state == LinkStatus.TOO_LARGE)
        )
        return int(count or 0)

    async def oldest_sync_due(self, now: datetime) -> datetime | None:
        """When the longest waiting account came due that a sync loop could claim now
        (`CalendarAccount.due`, no lease running: as `lease_repository.claim` asks)."""
        return await self.session.scalar(
            select(func.min(CalendarAccount.next_sync_at)).where(
                CalendarAccount.due(now),
                or_(CalendarAccount.leased_until.is_(None), CalendarAccount.leased_until <= now),
            )
        )

    async def oldest_reminder_due(self, now: datetime) -> datetime | None:
        """When the longest waiting reminder came due (the due loop claims by `next_at`
        alone; one set aside is due again later)."""
        return await self.session.scalar(
            select(func.min(CalendarEventReminder.next_at)).where(
                CalendarEventReminder.next_at <= now
            )
        )
