"""The checks of what an agent is given (`service.py` says when each applies): a chat
connection of the organisation with the model named, an active responsible person who
is no guest, a level the actor may grant, and the shape of an external agent."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.errors import Conflict, Forbidden, ValidationFailed
from app.core.principal import SystemRole
from app.modules.agents.models import Agent
from app.modules.agents.standing import agent_not_found
from app.modules.agents.toolbox.policy import may_grant_level
from app.modules.ai.effective import CHAT_PURPOSES
from app.modules.ai.repository import ConnectionRepository
from app.modules.users.repository import UserRepository


def external_invalid() -> ValidationFailed:
    return ValidationFailed(
        "An external agent has no connection or model, is nobody's own and has level 2 at most",
        code="agent.external_invalid",
    )


def not_built_in(agent: Agent) -> None:
    """The assistant is set up on its own page (`modules/assistant/setup.py`), only its
    tools and skills like any agent's; it is never deleted."""
    if agent.assistant:
        raise Conflict(code="agent.built_in")


async def require_agents(session: AsyncSession, actor: Actor) -> None:
    if not await can(session, actor, Action.AGENT_MANAGE):
        raise agent_not_found()


def check_level(actor: Actor, level: int) -> None:
    if not may_grant_level(actor, level):
        raise Forbidden(code="agent.level_denied")


async def usable_connection(
    session: AsyncSession, org_id: uuid.UUID, connection_id: uuid.UUID, model: str
) -> None:
    connection = await ConnectionRepository(session, org_id).get_shared(connection_id)
    if connection is None:
        raise ValidationFailed(code="ai.connection_not_found")
    if connection.purpose not in CHAT_PURPOSES:
        raise ValidationFailed(code="ai.connection_not_chat")
    if model not in connection.models:
        raise ValidationFailed(code="ai.model_unknown")


async def check_responsible(session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> None:
    user = await UserRepository(session).get(org_id, user_id)
    if user is None or not user.is_active or user.system_role == SystemRole.GUEST:
        raise ValidationFailed(code="agent.responsible_invalid")
