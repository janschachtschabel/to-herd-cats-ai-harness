"""SQL for event proposals (`proposals.py`). Every statement is scoped by the
organisation and by the proposal's person: nobody else's proposal is found (an
admin's neither)."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.models import Calendar
from app.modules.calendars.proposal_models import CalendarEventProposal, EventProposalState
from app.modules.messaging.notification_models import Notification, NotificationReason


class ProposalRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, proposal: CalendarEventProposal) -> CalendarEventProposal:
        self.session.add(proposal)
        await self.session.flush()
        return proposal

    async def own(
        self, user_id: uuid.UUID, proposal_id: uuid.UUID, *, lock: bool = False
    ) -> CalendarEventProposal | None:
        """The person's proposal (locked for a decision, read afresh)."""
        stmt = select(CalendarEventProposal).where(
            CalendarEventProposal.org_id == self.org_id,
            CalendarEventProposal.user_id == user_id,
            CalendarEventProposal.id == proposal_id,
        )
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        found: CalendarEventProposal | None = await self.session.scalar(stmt)
        return found

    async def open_page(
        self,
        user_id: uuid.UUID,
        now: datetime,
        *,
        after: uuid.UUID | None,
        limit: int,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[CalendarEventProposal]:
        """The person's open proposals not expired at `now`, in calendars not archived
        (review R19-9: such a one only waits to expire), by id (oldest first); with
        `start`/`end`, only those whose event reaches into `[start, end)`."""
        live = select(Calendar.id).where(
            Calendar.id == CalendarEventProposal.calendar_id, Calendar.archived_at.is_(None)
        )
        stmt = (
            select(CalendarEventProposal)
            .where(
                live.exists(),
                CalendarEventProposal.org_id == self.org_id,
                CalendarEventProposal.user_id == user_id,
                CalendarEventProposal.state == EventProposalState.OPEN,
                CalendarEventProposal.expires_at > now,
            )
            .order_by(CalendarEventProposal.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(CalendarEventProposal.id > after)
        if start is not None:
            stmt = stmt.where(CalendarEventProposal.ends_at > start)
        if end is not None:
            stmt = stmt.where(CalendarEventProposal.starts_at < end)
        return list((await self.session.scalars(stmt)).all())

    async def tell(self, proposal: CalendarEventProposal) -> Notification | None:
        """The one `event_proposal` notification of the proposal's person; the new row,
        or None when it is there already."""
        row = {
            "org_id": self.org_id,
            "user_id": proposal.user_id,
            "reason": NotificationReason.EVENT_PROPOSAL,
            "event_proposal_id": proposal.id,
            "created_at": func.now(),
        }
        stmt = (
            insert(Notification)
            .values([row])
            .on_conflict_do_nothing(
                index_elements=["user_id", "event_proposal_id", "reason"],
                index_where=Notification.event_proposal_id.is_not(None),
            )
            .returning(Notification)
        )
        told: Notification | None = await self.session.scalar(stmt)
        return told
