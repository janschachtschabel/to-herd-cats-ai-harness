"""Search in pages, for the search service: the actor's spaces and drafts, narrowed to
the spaces AI may read (`within`) and unlocked pages for an agent's tool; the SQL is
`repository.py`'s. The sister of `tickets/search.py` and `wiki/file_search.py`."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, visible_space_ids
from app.modules.search.repository import PageHit, SearchRepository, SearchScope
from app.modules.spaces.models import Space
from app.modules.tags.models import SubjectType
from app.modules.tags.repository import tag_repository


@dataclass(frozen=True, slots=True)
class SearchHit:
    """A page. `snippet`: plain text with the matches between `⟦` and `⟧`."""

    type: Literal["page"]
    id: uuid.UUID
    space_id: uuid.UUID
    space_name: str
    title: str
    path: str
    snippet: str
    score: float


class PageSearch:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find(
        self,
        actor: Actor,
        q: str,
        *,
        space_id: uuid.UUID | None,
        tag_ids: Sequence[uuid.UUID],
        after: tuple[float, uuid.UUID] | None,
        limit: int,
        within: Select[uuid.UUID] | None = None,
    ) -> list[SearchHit]:
        """Best first, below `after` (score, id); with `space_id`, only that space; with
        `tag_ids`, only pages carrying every one of them."""
        rows = await self._repository(actor, within).pages(
            q,
            space_id=space_id,
            among=self._among(actor, tag_ids),
            after=after,
            limit=limit,
        )
        return [_hit(row) for row in rows]

    async def ranks(
        self,
        actor: Actor,
        q: str,
        *,
        space_id: uuid.UUID | None,
        tag_ids: Sequence[uuid.UUID],
        limit: int,
        within: Select[uuid.UUID] | None = None,
    ) -> list[tuple[uuid.UUID, float]]:
        """As `find`, the ids and scores alone."""
        among = self._among(actor, tag_ids)
        return await self._repository(actor, within).ranks(
            q, space_id=space_id, among=among, limit=limit
        )

    async def named(
        self,
        actor: Actor,
        q: str,
        ids: list[uuid.UUID],
        *,
        within: Select[uuid.UUID] | None = None,
    ) -> list[SearchHit]:
        """The pages of `ids` the actor may see, in no order."""
        return [_hit(row) for row in await self._repository(actor, within).named(q, ids)]

    def seen(
        self,
        actor: Actor,
        *,
        space_id: uuid.UUID | None,
        tag_ids: Sequence[uuid.UUID],
        within: Select[uuid.UUID] | None = None,
    ) -> Select[uuid.UUID, int]:
        """Everything `find` could find, whatever the words, with its text's version."""
        among = self._among(actor, tag_ids)
        return self._repository(actor, within).seen(space_id=space_id, among=among)

    def _among(self, actor: Actor, tag_ids: Sequence[uuid.UUID]) -> list[Select[uuid.UUID]]:
        tags = tag_repository(self.session, actor)
        return [tags.subject_ids(SubjectType.PAGE, [t]) for t in tag_ids]

    def _repository(self, actor: Actor, within: Select[uuid.UUID] | None) -> SearchRepository:
        readable = visible_space_ids(actor)
        drafts = draft_space_ids(actor)
        if within is not None:
            readable = readable.where(Space.id.in_(within))
            drafts = drafts.where(Space.id.in_(within))
        scope = SearchScope(actor.org_id, readable, drafts, ai=within is not None)
        return SearchRepository(self.session, scope)


def _hit(r: PageHit) -> SearchHit:
    return SearchHit(
        "page", r.page_id, r.space_id, r.space_name, r.title, r.path, r.snippet, r.score
    )
