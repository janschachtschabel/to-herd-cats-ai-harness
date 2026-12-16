"""The SQL of what an agent's run may know of mailboxes (`agent_access.py`, plan M11
tasks 18 and 19): a person's own mailboxes she opened to her agents, the team
mailboxes of her spaces a run may write to, and whether a space lies within the AI
policy for a data location."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, member_space_ids
from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.mail.models import Mailbox
from app.modules.spaces.models import Space


class AgentMailRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def opened_to_agents(self, owner_id: uuid.UUID) -> list[Mailbox]:
        """Her personal mailboxes with `ai_access` on, oldest first (never a space's:
        `owner_id` is set on personal ones alone)."""
        stmt = (
            select(Mailbox)
            .where(
                Mailbox.org_id == self.org_id,
                Mailbox.owner_id == owner_id,
                Mailbox.space_id.is_(None),
                Mailbox.ai_access.is_(True),
            )
            .order_by(Mailbox.id)  # UUIDv7: oldest first
        )
        return list((await self.session.scalars(stmt)).all())

    async def team_mailboxes(self, actor: Actor, location: DataLocation) -> list[Mailbox]:
        """Team mailboxes of the spaces `actor` belongs to (never by admin power) whose
        AI policy admits `location`, oldest first; whether it may send there is
        `access.can`'s (task 19)."""
        stmt = (
            select(Mailbox)
            .where(
                Mailbox.org_id == self.org_id,
                Mailbox.space_id.in_(member_space_ids(actor)),
                Mailbox.space_id.in_(ai_space_ids(self.org_id, location)),
            )
            .order_by(Mailbox.id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def personal_space_allows(
        self, owner_id: uuid.UUID, location: DataLocation
    ) -> uuid.UUID | None:
        """Her personal space, when its AI policy admits `location`."""
        stmt = select(Space.id).where(
            Space.org_id == self.org_id,
            Space.owner_user_id == owner_id,
            Space.id.in_(ai_space_ids(self.org_id, location)),
        )
        return await self.session.scalar(stmt)
