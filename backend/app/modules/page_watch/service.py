"""Watching pages (spec 2027-01-01-seitenbaum, part C). The lists' rule holds: a page a
person may read now in a space she belongs to, never by admin power; anything else answers
like an unknown id. Nothing of it is audited or announced: it is nobody else's business.
Who is told of a change: `handlers.py`."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, member_space_ids
from app.core.errors import Conflict, Forbidden
from app.core.principal import PrincipalType
from app.core.repository import advisory_xact_lock
from app.modules.page_watch.models import WatchState
from app.modules.page_watch.repository import PageWatchRepository
from app.modules.wiki.models import Page
from app.modules.wiki.repository import page_seen
from app.modules.wiki.visibility import page_not_found

MAX_WATCHES = 200


class PageWatchService:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        if actor.principal.type != PrincipalType.USER:
            raise Forbidden()
        self.session = session
        self.person = actor.principal.id
        self.repo = PageWatchRepository(session, actor.org_id)
        self.seen = page_seen(actor.org_id, member_space_ids(actor), draft_space_ids(actor))

    async def _page(self, page_id: uuid.UUID) -> Page:
        page = await self.repo.page(self.seen, page_id)
        if page is None:
            raise page_not_found()
        return page

    async def state(self, page_id: uuid.UUID) -> WatchState:
        page = await self._page(page_id)
        hers = await self.repo.get(self.person, page_id)
        above = await self.repo.above(self.person, page)
        return WatchState(watching=hers is not None, with_children=bool(hers), above=above)

    async def watch(self, page_id: uuid.UUID, *, with_children: bool) -> None:
        await self._page(page_id)
        await advisory_xact_lock(self.session, f"page-watch:{self.person}")
        if await self.repo.get(self.person, page_id) is None:
            if await self.repo.count(self.person, self.seen) >= MAX_WATCHES:
                raise Conflict(code="page_watch.limit", details={"limit": MAX_WATCHES})
        await self.repo.put(self.person, page_id, with_children)

    async def stop(self, page_id: uuid.UUID) -> None:
        """Always possible, also for what she may not read any more."""
        await self.repo.remove(self.person, page_id)
