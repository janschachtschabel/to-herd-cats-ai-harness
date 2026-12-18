"""Full-text search (spec 11, full text only) over what the actor may see: pages,
since M3 messages (`messaging/search.py`), since M4 tickets (`tickets/search.py`) and
since M5 rest converted files (`wiki/file_search.py`), in one ranking with one cursor.

Visibility is decided in SQL by the same rules as everywhere else (`core/access.py`):
spaces the actor may read, drafts only where it holds `page.edit`; messages where
their conversation is visible; tickets in the spaces where it holds `ticket.read`;
files as their page (the file name is not searched). A
space filter the actor may not read is 404 `space.not_found`, as for an unknown id;
with a space, messages come from its channels and threads only. Tags narrow to pages
and tickets (messages and files carry none). Empty input is an empty result, not an
error. An agent's `search` tool uses `for_ai` (pages, tickets and files AI may read,
no messages).

Every kind is fetched best first below the cursor, `limit + 1` each, and merged by
(score descending, id): every hit of the merged page is ranked before every hit left
out, so the (score, id) cursor of its last hit continues every list.
"""

import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, draft_space_ids, require, visible_space_ids
from app.core.pagination import PageParams, decode_score_cursor, encode_score_cursor
from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.messaging.search import MessageHit, MessageSearch
from app.modules.search.repository import SearchRepository, SearchScope
from app.modules.spaces.models import Space
from app.modules.tags.models import SubjectType
from app.modules.tags.repository import tag_repository
from app.modules.tickets.search import TicketHit, TicketSearch
from app.modules.wiki.file_search import FileHit, FileSearch

HitType = Literal["page", "message", "ticket", "file"]
HIT_TYPES: tuple[HitType, ...] = ("page", "message", "ticket", "file")
MAX_QUERY_CHARS = 1000


@dataclass(frozen=True, slots=True)
class SearchHit:
    """`snippet`: plain text with the matches between `⟦` and `⟧`."""

    type: HitType
    id: uuid.UUID
    space_id: uuid.UUID
    space_name: str
    title: str
    path: str
    snippet: str
    score: float


AnyHit = SearchHit | MessageHit | TicketHit | FileHit
AiHit = SearchHit | TicketHit | FileHit


class SearchService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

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
        after = decode_score_cursor(params.cursor) if params.cursor else None
        if space_id is not None:
            await require(self.session, actor, Action.SPACE_READ, space_id)
        q = q.strip()[:MAX_QUERY_CHARS]
        tag_ids = list(dict.fromkeys(tag_ids or ()))
        hits: list[AnyHit] = []
        if q and "page" in types:
            hits.extend(await self._pages(actor, q, space_id, tag_ids, after, params.limit + 1))
        if q and "message" in types and not tag_ids:
            hits.extend(
                await MessageSearch(self.session).find(
                    actor, q, space_id=space_id, after=after, limit=params.limit + 1
                )
            )
        if q and "ticket" in types:
            hits.extend(
                await TicketSearch(self.session).find(
                    actor,
                    q,
                    space_id=space_id,
                    tag_ids=tag_ids,
                    after=after,
                    limit=params.limit + 1,
                )
            )
        if q and "file" in types and not tag_ids:
            hits.extend(
                await FileSearch(self.session).find(
                    actor, q, space_id=space_id, after=after, limit=params.limit + 1
                )
            )
        hits.sort(key=lambda hit: (-hit.score, _id(hit)))
        items = hits[: params.limit]
        more = len(hits) > params.limit
        cursor = encode_score_cursor(items[-1].score, _id(items[-1])) if more else None
        return pagination.Page[AnyHit](items=items, next_cursor=cursor)

    async def for_ai(
        self, actor: Actor, q: str, *, location: DataLocation, limit: int
    ) -> list[AiHit]:
        """For an agent's `search` tool (spec 7.3, 11): pages, tickets and converted
        files, best first, only in spaces whose policy lets a connection at `location`
        receive them, and no page or file locked for AI (nor a file on a locked page);
        all in the statements that apply the rights, so nothing else shows up, not
        even as a title or a snippet."""
        q = q.strip()[:MAX_QUERY_CHARS]
        if not q:
            return []
        spaces = ai_space_ids(actor.org_id, location)
        hits: list[AiHit] = []
        hits.extend(await self._pages(actor, q, None, [], None, limit, ai_spaces=spaces))
        hits.extend(
            await TicketSearch(self.session).find(
                actor, q, space_id=None, tag_ids=[], after=None, limit=limit, within=spaces
            )
        )
        hits.extend(
            await FileSearch(self.session).find(
                actor,
                q,
                space_id=None,
                after=None,
                limit=limit,
                within=spaces,
                ai_location=location,
            )
        )
        hits.sort(key=lambda hit: (-hit.score, hit.id))
        return hits[:limit]

    async def _pages(
        self,
        actor: Actor,
        q: str,
        space_id: uuid.UUID | None,
        tag_ids: list[uuid.UUID],
        after: tuple[float, uuid.UUID] | None,
        limit: int,
        *,
        ai_spaces: Select[uuid.UUID] | None = None,
    ) -> list[SearchHit]:
        tags = tag_repository(self.session, actor)
        among = [tags.subject_ids(SubjectType.PAGE, [t]) for t in tag_ids]
        readable = visible_space_ids(actor)
        drafts = draft_space_ids(actor)
        if ai_spaces is not None:
            readable = readable.where(Space.id.in_(ai_spaces))
            drafts = drafts.where(Space.id.in_(ai_spaces))
        scope = SearchScope(actor.org_id, readable, drafts, ai=ai_spaces is not None)
        rows = await SearchRepository(self.session, scope).pages(
            q, space_id=space_id, among=among, after=after, limit=limit
        )
        return [
            SearchHit(
                "page", r.page_id, r.space_id, r.space_name, r.title, r.path, r.snippet, r.score
            )
            for r in rows
        ]


def _id(hit: AnyHit) -> uuid.UUID:
    return hit.message_id if isinstance(hit, MessageHit) else hit.id
