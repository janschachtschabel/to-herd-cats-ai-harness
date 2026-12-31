import uuid

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.models import Agent
from app.modules.automations.models import Automation, AutomationState
from app.modules.users.models import User
from app.modules.wiki_care.models import WikiCare


class CareRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session, self.org_id = session, org_id

    async def agent_of(self, space_id: uuid.UUID) -> Agent | None:
        return await self.session.scalar(
            select(Agent)
            .join(WikiCare, WikiCare.agent_id == Agent.id)
            .where(WikiCare.space_id == space_id, WikiCare.org_id == self.org_id)
        )

    async def owners(self, agent_id: uuid.UUID, space_id: uuid.UUID) -> set[uuid.UUID]:
        """The people still acting whose tasks have the agent watch the space now."""
        rows = await self.session.scalars(
            select(Automation.owner_user_id)
            .join(User, User.id == Automation.owner_user_id)
            .where(
                Automation.org_id == self.org_id,
                Automation.agent_id == agent_id,
                Automation.state == AutomationState.ACTIVE,
                Automation.watch_space_id == space_id,
                User.is_active,
            )
        )
        return set(rows)

    async def tasks(
        self, agent_id: uuid.UUID, space_id: uuid.UUID, weekly: list[str]
    ) -> list[Automation]:
        """The agent's tasks that watch the space, and its `weekly` check, whoever's."""
        rows = await self.session.scalars(
            select(Automation)
            .where(
                Automation.org_id == self.org_id,
                Automation.agent_id == agent_id,
                Automation.state != AutomationState.DELETED,
                or_(Automation.watch_space_id == space_id, Automation.instruction.in_(weekly)),
            )
            .order_by(Automation.id)
        )
        return list(rows)

    async def put(self, space_id: uuid.UUID, agent_id: uuid.UUID) -> None:
        row = insert(WikiCare).values(space_id=space_id, org_id=self.org_id, agent_id=agent_id)
        await self.session.execute(
            row.on_conflict_do_update(
                index_elements=[WikiCare.space_id], set_={"agent_id": row.excluded.agent_id}
            )
        )
