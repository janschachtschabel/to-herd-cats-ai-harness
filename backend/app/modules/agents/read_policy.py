"""Whether what a run read may go to a data location now (plan M8 decision 8, M10
decision 20 and I18): the strictest current policy of every space it read (where it
was read, where its page or ticket is now, and the spaces of the person's own rows,
`Reads.own_spaces`: the mark says who may read them, not where they may go), and what
stands behind the chats' questions it was given (`told.py`).

The step's checks (`step_checks.policy_allows`: before a model call or an external
tool) end a run whose read page was since locked for AI, trashed or deleted;
a calendar tool (`toolbox/calendar_write_checks.copy_out_for`: a linked calendar is
the location `external`) takes that as "no"."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.actor import Reads
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.told import behind
from app.modules.ai.models import DataLocation
from app.modules.ai.policy import ANY, connection_allowed, strictest


async def reads_allowed_at(
    session: AsyncSession, org_id: uuid.UUID, reads: Reads, location: DataLocation
) -> bool | None:
    """Whether what `reads` hold may go to `location` now; None when something read is
    blocked now (a page locked for AI, trashed or deleted, a ticket deleted)."""
    repo = ReadRepository(session, org_id)
    now = await repo.now(reads)
    if now.blocked:
        return None
    told = await behind(session, org_id, reads.told)
    if told.blocked:
        return None
    read = reads.spaces | reads.own_spaces | now.spaces | told.policy
    policy = strictest([ANY, *await repo.policies(read)])
    return connection_allowed(location, policy)
