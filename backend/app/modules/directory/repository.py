"""People, groups and (for those with `ai.use`) agents by name, for pickers: one query
over all of them, sorted by name. The one rule of which agents an asker may name
(`nameable`: not drafts, a personal agent only its owner's, with a space only its
members) serves the search and, by id, the calendars' invitations and free/busy
(`nameable_agents`; module review M10a, A-7), which so never import `agents`."""

import uuid
from collections.abc import Collection
from typing import NamedTuple

from sqlalchemy import (
    ColumnElement,
    ScalarSelect,
    String,
    and_,
    func,
    literal,
    or_,
    select,
    tuple_,
    union_all,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.access_repository import person_reads_space
from app.core.principal import PrincipalType
from app.modules.agents.models import Agent, AgentKind, AgentStatus
from app.modules.groups.models import Group
from app.modules.spaces.models import SpaceMember
from app.modules.users.models import User


class DirectoryEntry(NamedTuple):
    type: PrincipalType
    id: uuid.UUID
    name: str
    key: str  # the sort key (lower-cased name), for the cursor
    kind: AgentKind | None = None  # an agent's kind (plan M8); None for people and groups


def nameable(
    org_id: uuid.UUID, viewer: uuid.UUID | None, space_id: uuid.UUID | None = None
) -> ColumnElement[bool]:
    """The agents `viewer` may name: of the organisation, not drafts, a personal agent
    only its owner's; with `space_id`, only the space's members. Whether the asker may
    see agents at all (`ai.use`) is the caller's to judge."""
    clause = and_(
        Agent.org_id == org_id,
        Agent.status != AgentStatus.DRAFT,
        ~Agent.assistant,  # no colleague: reached through its chats alone
        or_(Agent.owner_user_id.is_(None), Agent.owner_user_id == viewer),
    )
    if space_id is None:
        return clause
    member = select(SpaceMember.member_id).where(
        SpaceMember.space_id == space_id,
        SpaceMember.member_type == PrincipalType.AGENT,
        SpaceMember.member_id == Agent.id,
    )
    return and_(clause, member.exists())


def agent_name(
    org_id: uuid.UUID, agent_id: InstrumentedAttribute[uuid.UUID | None]
) -> ScalarSelect[str]:
    """The name of the agent `agent_id` names (a correlated column), for lists that show
    who was named before (an attendee); none for an id that is no agent."""
    return select(Agent.name).where(Agent.org_id == org_id, Agent.id == agent_id).scalar_subquery()


class DirectoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def nameable_agents(
        self,
        org_id: uuid.UUID,
        ids: Collection[uuid.UUID],
        *,
        viewer: uuid.UUID,
        space_id: uuid.UUID | None = None,
    ) -> set[uuid.UUID]:
        """Which of the agents `ids` `viewer` may name (`nameable`)."""
        if not ids:
            return set()
        stmt = select(Agent.id).where(nameable(org_id, viewer, space_id), Agent.id.in_(ids))
        return set((await self.session.scalars(stmt)).all())

    async def names(
        self,
        org_id: uuid.UUID,
        users: Collection[uuid.UUID],
        agents: Collection[uuid.UUID],
        *,
        viewer: uuid.UUID,
        assistant: bool = False,
    ) -> dict[tuple[str, uuid.UUID], str]:
        """The names the people `users` and the agents `agents` go by, keyed by
        (principal type, id), for lists that show who was named before (an invitee);
        an agent only as `viewer` may name it (`nameable`: a personal agent only its
        owner's, no draft; review RC19-2) and, with `assistant`, the AI chat, which wrote
        something others see though nobody can address it; an id that is no person of
        the organisation or no agent she may name is left out."""
        people = select(literal(PrincipalType.USER.value), User.id, User.name).where(
            User.org_id == org_id, User.id.in_(users)
        )
        may_name = nameable(org_id, viewer)
        if assistant:
            may_name = or_(may_name, Agent.assistant)
        named = select(literal(PrincipalType.AGENT.value), Agent.id, Agent.name).where(
            Agent.org_id == org_id, may_name, Agent.id.in_(agents)
        )
        rows = await self.session.execute(union_all(people, named))
        return {(kind, id_): name for kind, id_, name in rows}

    async def search(
        self,
        org_id: uuid.UUID,
        text: str,
        types: frozenset[PrincipalType],
        after: tuple[str, uuid.UUID] | None,
        limit: int,
        space_id: uuid.UUID | None = None,
        viewer: uuid.UUID | None = None,
    ) -> list[DirectoryEntry]:
        """Active people, groups and agents that are not drafts, whose name contains
        `text`; case-insensitive, `%` and `_` taken literally. Never the email: members
        must not probe addresses.
        With `space_id`, only the people who may read that space and the agents that
        are its members. Personal agents only for their owner (`viewer`), never for
        anyone else."""
        parts = []
        if PrincipalType.USER in types:
            people = select(
                literal(PrincipalType.USER.value, String).label("type"),
                User.id.label("id"),
                User.name.label("name"),
                literal(None, String).label("kind"),
            ).where(
                User.org_id == org_id,
                User.is_active.is_(True),
                User.name.icontains(text, autoescape=True),
            )
            if space_id is not None:
                people = people.where(person_reads_space(literal(space_id)))
            parts.append(people)
        if PrincipalType.AGENT in types:
            agents = select(
                literal(PrincipalType.AGENT.value, String).label("type"),
                Agent.id.label("id"),
                Agent.name.label("name"),
                Agent.kind.label("kind"),
            ).where(nameable(org_id, viewer, space_id), Agent.name.icontains(text, autoescape=True))
            parts.append(agents)
        if PrincipalType.GROUP in types:
            parts.append(
                select(
                    literal(PrincipalType.GROUP.value, String).label("type"),
                    Group.id.label("id"),
                    Group.name.label("name"),
                    literal(None, String).label("kind"),
                ).where(Group.org_id == org_id, Group.name.icontains(text, autoescape=True))
            )
        if not parts:
            return []
        both = union_all(*parts).subquery()
        key = func.lower(both.c.name)
        stmt = select(both.c.type, both.c.id, both.c.name, key, both.c.kind).order_by(
            key, both.c.id
        )
        if after is not None:
            stmt = stmt.where(tuple_(key, both.c.id) > tuple_(literal(after[0]), after[1]))
        rows = (await self.session.execute(stmt.limit(limit))).all()
        return [
            DirectoryEntry(PrincipalType(t), i, n, k, AgentKind(kind) if kind else None)
            for t, i, n, k, kind in rows
        ]
