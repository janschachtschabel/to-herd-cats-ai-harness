import uuid
from collections.abc import Collection

from sqlalchemy import (
    ScalarSelect,
    Select,
    Text,
    and_,
    cast,
    distinct,
    exists,
    func,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.agents.models import Agent, AgentStatus
from app.modules.automations.models import Automation, AutomationKind, AutomationState, EventType
from app.modules.spaces.models import SpaceMember
from app.modules.users.models import User
from app.modules.wiki.models import Page, PageVersion, SpaceFilesPage
from app.modules.wiki_care.models import WikiCare

TASKS = 3  # what setting a care up makes (`service._tasks`)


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

    async def kept(self, space_ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """Those of the spaces whose wiki an agent keeps now, as `CareService._owners` judges
        one: the agent is active and a member, and a task of a person still acting has it
        watch the space. Only that it is so, for whoever reads the space: never by whom."""
        rows = await self.session.scalars(
            select(WikiCare.space_id)
            .join(Agent, Agent.id == WikiCare.agent_id)
            .join(
                SpaceMember,
                and_(
                    SpaceMember.space_id == WikiCare.space_id,
                    SpaceMember.member_type == PrincipalType.AGENT,
                    SpaceMember.member_id == Agent.id,
                ),
            )
            .join(
                Automation,
                and_(
                    Automation.agent_id == Agent.id,
                    Automation.watch_space_id == WikiCare.space_id,
                    Automation.state == AutomationState.ACTIVE,
                ),
            )
            .join(User, User.id == Automation.owner_user_id)
            .where(
                WikiCare.org_id == self.org_id,
                WikiCare.space_id.in_(space_ids),
                Agent.status == AgentStatus.ACTIVE,
                User.is_active,
            )
            .distinct()
        )
        return set(rows)

    async def spaces_of(self, agent_id: uuid.UUID) -> set[uuid.UUID]:
        """The spaces whose wiki the agent keeps."""
        rows = await self.session.scalars(
            select(WikiCare.space_id).where(
                WikiCare.org_id == self.org_id, WikiCare.agent_id == agent_id
            )
        )
        return set(rows)

    async def has_top_page(self, space_id: uuid.UUID, path: str, titles: Collection[str]) -> bool:
        """Whether the space's top-level page at `path` bears one of the titles."""
        return await self._any(
            select(Page.id).where(
                Page.org_id == self.org_id,
                Page.space_id == space_id,
                Page.path == path,
                Page.trashed_at.is_(None),
                Page.title.in_(titles),
            )
        )

    async def kept_page(
        self, agent_id: uuid.UUID, space_id: uuid.UUID, titles: Collection[str]
    ) -> uuid.UUID | None:
        """The one top-level page with one of the titles that the agent keeps: the one its
        instructions name, else the oldest."""
        named = Agent.instructions.contains(cast(Page.id, Text))
        return await self.session.scalar(
            select(Page.id)
            .join(Agent, Agent.id == agent_id)
            .where(
                Page.org_id == self.org_id,
                Page.space_id == space_id,
                Page.parent_id.is_(None),
                Page.trashed_at.is_(None),
                Page.title.in_(titles),
            )
            .order_by(named.desc(), Page.id)
            .limit(1)
        )

    async def keepers_alone(self, agent_id: uuid.UUID, page: Page) -> bool:
        """Whether the agent, or one that kept the page's space before it, made the page and
        nobody else wrote a version of it. Who kept a space had both its tasks there, for
        pages and for files (a deleted task keeps its row)."""
        before = (
            select(Automation.agent_id)
            .where(
                Automation.org_id == self.org_id,
                Automation.watch_space_id == page.space_id,
                Automation.event_type.in_((EventType.PAGE_CHANGED, EventType.ATTACHMENT_UPLOADED)),
            )
            .group_by(Automation.agent_id)
            .having(func.count(distinct(Automation.event_type)) == 2)
        )
        keepers = {agent_id, *await self.session.scalars(before)}
        if page.created_by_type != PrincipalType.AGENT or page.created_by_id not in keepers:
            return False
        return not await self._any(
            select(PageVersion.id).where(
                PageVersion.org_id == self.org_id,
                PageVersion.page_id == page.id,
                or_(
                    PageVersion.author_type != PrincipalType.AGENT,
                    PageVersion.author_id.not_in(keepers),
                ),
            )
        )

    async def lies_loose(
        self, agent_id: uuid.UUID, space_id: uuid.UUID, page_id: uuid.UUID
    ) -> bool:
        """Whether the agent keeps the space's wiki and the page is the space's page for
        loose files (`wiki/space_files.py`)."""
        return await self._any(
            select(WikiCare.space_id)
            .join(SpaceFilesPage, SpaceFilesPage.space_id == WikiCare.space_id)
            .where(
                WikiCare.org_id == self.org_id,
                WikiCare.space_id == space_id,
                WikiCare.agent_id == agent_id,
                SpaceFilesPage.page_id == page_id,
            )
        )

    async def _any(self, stmt: Select[uuid.UUID]) -> bool:
        return bool(await self.session.scalar(select(exists(stmt))))

    async def check_of(self, space_id: uuid.UUID) -> Automation | None:
        """The active regular check of the agent that keeps the space, locked."""
        keeper = (
            select(WikiCare.agent_id)
            .where(WikiCare.org_id == self.org_id, WikiCare.space_id == space_id)
            .scalar_subquery()
        )
        return await self.session.scalar(
            select(Automation)
            .where(
                Automation.org_id == self.org_id,
                Automation.id.in_(_made_with(keeper)),
                Automation.kind == AutomationKind.RECURRING,
                Automation.state == AutomationState.ACTIVE,
            )
            .order_by(Automation.id)
            .limit(1)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    async def tasks(self, agent_id: uuid.UUID, space_id: uuid.UUID) -> list[Automation]:
        """The agent's tasks that watch the space, whoever's, and those made with it,
        whatever became of their words and times."""
        rows = await self.session.scalars(
            select(Automation)
            .where(
                Automation.org_id == self.org_id,
                Automation.agent_id == agent_id,
                Automation.state != AutomationState.DELETED,
                or_(Automation.watch_space_id == space_id, Automation.id.in_(_made_with(agent_id))),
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


def _made_with(agent_id: uuid.UUID | ScalarSelect[uuid.UUID]) -> Select[uuid.UUID]:
    """The tasks that setting the care up made: the agent's first ones, as they came with it
    in one transaction (ids are uuid7; a deleted task keeps its row)."""
    return (
        select(Automation.id)
        .where(Automation.agent_id == agent_id)
        .order_by(Automation.id)
        .limit(TASKS)
    )
