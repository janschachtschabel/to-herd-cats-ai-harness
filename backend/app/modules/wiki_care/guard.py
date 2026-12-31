"""What the agent that keeps a wiki may write itself (`agents/toolbox/wiki_tools`), whatever
its instructions, or a source it read, say: the index and the log of the space it keeps, and
pages an agent made and no person has changed since. Everything else it changes by a
proposal alone: pages people wrote, brought in or corrected, in any space, the page of rules
and the sources with all below them. A page is what it is by its title and place, as
`service.py` finds it; other agents are not concerned."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.wiki.models import Page
from app.modules.wiki_care.repository import CareRepository
from app.modules.wiki_care.texts import Part, titles

_ITS_OWN = frozenset(titles(Part.INDEX) + titles(Part.LOG))
_RULES = frozenset(titles(Part.RULES))


async def only_by_proposal(session: AsyncSession, agent_id: uuid.UUID, page: Page) -> bool:
    repo = CareRepository(session, page.org_id)
    kept = await repo.spaces_of(agent_id)
    if not kept:
        return False
    if page.parent_id is None and page.space_id in kept and page.title in _ITS_OWN:
        return False
    if page.parent_id is None and page.title in _RULES:
        return True
    top = page.path.split("/")[0]
    if await repo.has_top_page(page.space_id, top, titles(Part.SOURCES)):
        return True
    return page.created_by_type != PrincipalType.AGENT or await repo.person_wrote(page.id)
