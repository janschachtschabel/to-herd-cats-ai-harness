"""The search (spec 11) over what the actor may see: pages (`page_search.py`), since M3
messages (`messaging/search.py`), since M4 tickets (`tickets/search.py`) and since M5
rest converted files (`wiki/file_search.py`), in one ranking with one cursor.

Visibility is decided in SQL by the same rules as everywhere else (`core/access.py`):
spaces the actor may read, drafts only where it holds `page.edit`; messages where
their conversation is visible; tickets in the spaces where it holds `ticket.read`;
files as their page (the file name is not searched). A
space filter the actor may not read is 404 `space.not_found`, as for an unknown id;
with a space, messages come from its channels and threads only. Tags narrow to pages
and tickets (messages and files carry none). Empty input is an empty result, not an
error. An agent's `search` tool uses `for_ai` (pages, tickets and files AI may read,
no messages).

Two ways to the same shape of answer:

- **words**: full text. Every kind is fetched best first below the cursor, `limit + 1`
  each, and merged by (score descending, id): every hit of the merged page is ranked
  before every hit left out, so the (score, id) cursor of its last hit continues every
  list.
- **words and meaning** (`hybrid.py`), when the query has a vector (`near.py`): the
  semantic index's nearest chunks fused with the full text's best.

A list is continued the way it was begun (`cursor.py`), or not at all: 409
`search.list_expired`. The vector is made with no
transaction open, so only a caller that lets its own go gets one: the route gives
`between` (its session's commit, after the rights to a named space were judged), an
agent's step and `/mcp` hand `for_ai` what they prepared before; anyone else searches by
words.
"""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Iterable, Sequence
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.errors import Conflict
from app.core.pagination import PageParams
from app.modules.ai.models import DataLocation
from app.modules.search import cursor, near
from app.modules.search.cursor import After, Shown
from app.modules.search.fusion import HitType
from app.modules.search.hybrid import AGENT_SIMILARITY, Hybrid
from app.modules.search.kinds import HIT_TYPES, AnyHit, Kind, id_of, kinds
from app.modules.search.near import MAX_QUERY_CHARS, Near, query_of
from app.modules.search.page_search import SearchHit
from app.modules.tickets.search import TicketHit
from app.modules.wiki.file_search import FileHit

__all__ = [
    "HIT_TYPES",
    "MAX_QUERY_CHARS",
    "AiHit",
    "AnyHit",
    "HitType",
    "SearchHit",
    "SearchService",
]

AiHit = SearchHit | TicketHit | FileHit
AI_TYPES: tuple[HitType, ...] = ("page", "ticket", "file")


class SearchService:
    def __init__(
        self, session: AsyncSession, *, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between

    async def search(
        self,
        actor: Actor,
        q: str,
        *,
        space_id: uuid.UUID | None = None,
        tag_ids: Iterable[uuid.UUID] | None = None,
        types: Sequence[HitType] = HIT_TYPES,
        params: PageParams,
    ) -> pagination.Page[AnyHit]:
        """Best first. With `space_id`, only that space; with `tag_ids`, only what
        carries every one of the tags (pages and tickets; no messages, no files)."""
        after = cursor.decode(params.cursor) if params.cursor else None
        if space_id is not None:
            await require(self.session, actor, Action.SPACE_READ, space_id)
        q = query_of(q)
        if not q:
            return pagination.Page[AnyHit](items=[])
        tags = list(dict.fromkeys(tag_ids or ()))
        asked = kinds(self.session, actor, q, types, space_id=space_id, tag_ids=tags)
        items: list[AnyHit]
        last: After | Shown | None
        if isinstance(after, After):
            items, last = await self._by_words(asked, after, params.limit)
        elif (found := await self._near(actor, q, asked, after)) is not None:
            items, last = await Hybrid(self.session, actor, q, found).page(
                asked, after, params.limit
            )
        else:
            items, last = await self._by_words(asked, None, params.limit)
        return pagination.Page[AnyHit](
            items=items, next_cursor=cursor.encode(last) if last else None
        )

    async def for_ai(
        self,
        actor: Actor,
        q: str,
        *,
        location: DataLocation,
        limit: int,
        near: Near | None = None,
        without: Collection[HitType] = (),
    ) -> list[AiHit]:
        """For an agent's `search` tool (spec 7.3, 11): pages, tickets and converted
        files, best first, only in spaces whose policy lets a connection at `location`
        receive them, and no page or file locked for AI (nor a file on a locked page);
        all in the statements that apply the rights, so nothing else shows up, not
        even as a title or a snippet. `without`: kinds the agent may not read."""
        types = tuple(kind for kind in AI_TYPES if kind not in without)
        q = query_of(q)
        if not q:
            return []
        asked = kinds(self.session, actor, q, types, ai=location)
        if near is not None:
            hybrid = Hybrid(self.session, actor, q, near, floor=AGENT_SIMILARITY)
            items, _ = await hybrid.page(asked, None, limit)
        else:
            items, _ = await self._by_words(asked, None, limit)
        return [hit for hit in items if isinstance(hit, AiHit)]

    async def _near(
        self, actor: Actor, q: str, asked: Sequence[Kind], after: Shown | None
    ) -> Near | None:
        """The query's vector; None: by words. A combined list goes on with it or not
        at all."""
        found = None
        if self.between is not None and any(kind.seen is not None for kind in asked):
            wait = near.WAIT if after is None else near.PAGE_WAIT
            asker = actor.principal.id
            found = await near.prepare(self._unit, actor.org_id, q, wait=wait, asker=asker)
        if after is not None and (found is None or found.index_id != after.index_id):
            raise Conflict(code="search.list_expired")
        return found

    @asynccontextmanager
    async def _unit(self) -> AsyncIterator[AsyncSession]:
        assert self.between is not None
        yield self.session
        await self.between()

    async def _by_words(
        self, asked: Sequence[Kind], after: After | None, limit: int
    ) -> tuple[list[AnyHit], After | None]:
        key = after.key if after is not None else None
        hits = [hit for kind in asked for hit in await kind.find(after=key, limit=limit + 1)]
        hits.sort(key=lambda hit: (-hit.score, id_of(hit)))
        items = hits[:limit]
        more = len(hits) > limit
        return items, After(items[-1].score, id_of(items[-1])) if more else None
