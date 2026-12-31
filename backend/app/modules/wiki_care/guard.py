"""What the agent that keeps a wiki may write itself (`agents/toolbox/wiki_tools`,
`wiki_creating`), whatever its instructions, or a source it read, say: the index and the log
of the space it keeps, and pages that it or the keeper before it made and nobody else has
changed since. Everything else it changes by a proposal alone: pages people wrote, brought
in, corrected or had another agent write, in any space, the page of rules and the sources
with all below them, where it makes no page either. A page is what it is by its title and
place, as `service.py` finds it; other agents are not concerned."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import Page
from app.modules.wiki_care.repository import CareRepository
from app.modules.wiki_care.texts import Part, titles

_RULES = frozenset(titles(Part.RULES))


async def only_by_proposal(session: AsyncSession, agent_id: uuid.UUID, page: Page) -> bool:
    repo = CareRepository(session, page.org_id)
    kept = await repo.spaces_of(agent_id)
    if not kept:
        return False
    if page.parent_id is None and page.space_id in kept:
        for part in (Part.INDEX, Part.LOG):
            if page.title in titles(part):
                return page.id != await repo.kept_page(agent_id, page.space_id, titles(part))
    if page.parent_id is None and page.title in _RULES:
        return True
    if await _among_the_sources(repo, page):
        return True
    return not await repo.keepers_alone(agent_id, page)


async def makes_by_proposal(
    session: AsyncSession, org_id: uuid.UUID, agent_id: uuid.UUID, parent: Page | None, title: str
) -> bool:
    """Whether the keeper may only propose the new page: below the sources, or as rules."""
    repo = CareRepository(session, org_id)
    if parent is None:
        return title in _RULES and bool(await repo.spaces_of(agent_id))
    return bool(await repo.spaces_of(agent_id)) and await _among_the_sources(repo, parent)


async def _among_the_sources(repo: CareRepository, page: Page) -> bool:
    top = page.path.split("/")[0]
    return await repo.has_top_page(page.space_id, top, titles(Part.SOURCES))
