"""Search in converted files (plan M5 rest, decision 9, task 5), for the search service
(`modules/search`).

A file is seen exactly as its page (`file_search_repository.py`, one statement): the
spaces the actor reads, drafts only where it sees drafts, nothing in the trash. With
`within`, only files in those spaces (an agent's tool: the spaces AI may read); with
`ai_location`, also only files AI may read at that location (`ai_readable`: neither
the file nor its page locked). Tags never narrow to files: they carry none (the
service leaves files out under a tag filter).
"""

import uuid

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, draft_space_ids, visible_space_ids
from app.modules.ai.models import DataLocation
from app.modules.spaces.models import Space
from app.modules.wiki.file_search_repository import FileHit, FileScope, FileSearchRepository

__all__ = ["FileHit", "FileSearch"]


class FileSearch:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find(
        self,
        actor: Actor,
        q: str,
        *,
        space_id: uuid.UUID | None,
        after: tuple[float, uuid.UUID] | None,
        limit: int,
        within: Select[uuid.UUID] | None = None,
        ai_location: DataLocation | None = None,
    ) -> list[FileHit]:
        """Best first, below `after` (score, id); with `space_id`, only that space."""
        return await self._repository(actor, within).hits(
            q, space_id=space_id, after=after, limit=limit, ai=ai_location
        )

    async def ranks(
        self,
        actor: Actor,
        q: str,
        *,
        space_id: uuid.UUID | None,
        limit: int,
        within: Select[uuid.UUID] | None = None,
        ai_location: DataLocation | None = None,
    ) -> list[tuple[uuid.UUID, float]]:
        """As `find`, the ids and scores alone (the combined search, `search/hybrid.py`)."""
        return await self._repository(actor, within).ranks(
            q, space_id=space_id, limit=limit, ai=ai_location
        )

    async def named(
        self,
        actor: Actor,
        q: str,
        ids: list[uuid.UUID],
        *,
        within: Select[uuid.UUID] | None = None,
        ai_location: DataLocation | None = None,
    ) -> list[FileHit]:
        """The files of `ids` the actor may see, in no order."""
        return await self._repository(actor, within).named(q, ids, ai=ai_location)

    def seen(
        self,
        actor: Actor,
        *,
        space_id: uuid.UUID | None,
        within: Select[uuid.UUID] | None = None,
        ai_location: DataLocation | None = None,
    ) -> Select[uuid.UUID, int]:
        """Every converted file the actor may see, with its text's version."""
        return self._repository(actor, within).seen(space_id=space_id, ai=ai_location)

    def _repository(self, actor: Actor, within: Select[uuid.UUID] | None) -> FileSearchRepository:
        readable = visible_space_ids(actor)
        drafts = draft_space_ids(actor)
        if within is not None:
            readable = readable.where(Space.id.in_(within))
            drafts = drafts.where(Space.id.in_(within))
        return FileSearchRepository(self.session, FileScope(actor.org_id, readable, drafts))
