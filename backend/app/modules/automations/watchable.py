"""Which spaces an event rule reporting into the caller's DM may watch (`placing.check`):
those the caller and the agent both read. Offered in the form, so nobody picks one that
is refused afterwards; the agent's own page, which only its managers see, is not needed.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, member_space_ids
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.agents.repository import AgentRepository
from app.modules.agents.standing import visible_agent
from app.modules.spaces.models import Space
from app.modules.spaces.repository import SpaceRepository


async def watchable_spaces(
    session: AsyncSession, actor: Actor, agent_id: uuid.UUID, params: PageParams
) -> Page[Space]:
    """The caller's own space first (404 `agent.not_found` for an agent she may not
    address)."""
    after = decode_id_cursor(params.cursor) if params.cursor else None
    agent = await visible_agent(session, actor, agent_id)
    reads = await AgentRepository(session, actor.org_id).roles(agent.id)
    rows = await SpaceRepository(session).page_among(
        member_space_ids(actor).where(Space.id.in_(reads)),
        after,
        params.limit + 1,
        own_of=actor.principal.id,
    )
    return id_page(rows, params.limit, lambda space: space.id)
