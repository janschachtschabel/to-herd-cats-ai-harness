"""What mail's gauges read (plan M11 task 15b): counts and the oldest due time, across
every organisation, never a row's content (`gauges.py`)."""

from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.models import Mailbox


class MailGaugeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def mailboxes_by_state(self) -> Mapping[str, int]:
        rows = await self.session.execute(
            select(Mailbox.state, func.count()).group_by(Mailbox.state)
        )
        return {str(state): int(count) for state, count in rows.all()}

    async def oldest_poll_due(self, now: datetime) -> datetime | None:
        """When the longest waiting mailbox came due that a poll loop could claim now
        (`Mailbox.due`, no lease running: as `lease_repository.claim` asks); a
        provider's wait counts from its end."""
        found: datetime | None = await self.session.scalar(
            select(func.min(func.greatest(Mailbox.next_poll_at, Mailbox.not_before))).where(
                Mailbox.due(now),
                or_(Mailbox.leased_until.is_(None), Mailbox.leased_until <= now),
            )
        )
        return found
