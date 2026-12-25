"""Who may be named as a member of a space, and by which name (`SpaceService`)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.errors import NotFound, ValidationFailed
from app.core.principal import Principal, PrincipalType
from app.modules.agents.models import AgentStatus
from app.modules.agents.repository import AgentRepository
from app.modules.agents.standing import owned_by
from app.modules.groups.repository import GroupRepository
from app.modules.users.repository import UserRepository


async def sees_agents(session: AsyncSession, actor: Actor) -> bool:
    return await can(session, actor, Action.AI_USE) or await can(
        session, actor, Action.AGENT_MANAGE
    )


async def member_name(session: AsyncSession, actor: Actor, principal: Principal) -> str:
    """The person's, group's or agent's name; 404 unless it exists in the
    organisation (an agent also for someone who may not see agents, a draft agent
    for someone without `agent.manage`; the chat's built-in agent for everyone, as it
    reads with the rights of whoever asks)."""
    org_id = actor.org_id
    if principal.type == PrincipalType.USER:
        if (user := await UserRepository(session).get(org_id, principal.id)) is None:
            raise NotFound(code="users.not_found")
        return user.name
    if principal.type == PrincipalType.AGENT:
        agent = await AgentRepository(session, org_id).get(principal.id)
        if agent is None or agent.assistant or not await sees_agents(session, actor):
            raise NotFound(code="agent.not_found")
        manages = await can(session, actor, Action.AGENT_MANAGE)
        draft = agent.status == AgentStatus.DRAFT
        if draft and not manages:
            raise NotFound(code="agent.not_found")  # a draft: as for `visible_agent`
        if agent.owner_user_id is not None:  # a personal agent stays at home
            if not (manages or owned_by(agent, actor)):
                raise NotFound(code="agent.not_found")
            raise ValidationFailed(code="agent.personal_space_only")
        return agent.name
    # Under the groups lock: a deletion running now finishes first (and then the
    # group is gone), or waits until this membership is committed and deletes it.
    groups = GroupRepository(session)
    await groups.lock_writes(org_id)
    if (group := await groups.get_current(org_id, principal.id)) is None:
        raise NotFound(code="groups.not_found")
    return group.name
