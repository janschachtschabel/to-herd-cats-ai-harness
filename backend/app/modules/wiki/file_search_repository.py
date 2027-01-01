"""The SQL of the search in converted files (plan M5 rest, decision 9, task 5), for
`file_search.py`.

Rights are part of the one statement (U2): a file is seen exactly as its page is
(`wiki.repository.page_seen`: the actor's organisation, a space it reads, outside the
trash, a draft only where it sees drafts); for an agent's tool also only what AI may
read (`ai/policy_filters.ai_readable`: the space's policy admits the location, neither
the file nor its page locked). A file matches when the query matches the
`search_tsv` of its conversion, which covers only the text's first `search_chars`
characters (review M5 RA3-1); only files that passed the sight are ranked, and a
query without a positive term finds none (RA5-2); the snippet is taken from that
same prefix, so nothing beyond what was searched is quoted. The file name is not
searched. Ties go by id. `ranks`, `seen` and `named` serve the combined search
(`search/hybrid.py`).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import (
    ColumnElement,
    Float,
    Select,
    Subquery,
    and_,
    cast,
    func,
    literal,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import REGCONFIG
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_readable
from app.modules.spaces.models import Space
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.repository import page_seen

START, STOP = "⟦", "⟧"  # the client highlights between them; no HTML
_HEADLINE = (
    f"StartSel={START}, StopSel={STOP}, MaxWords=30, MinWords=12, "
    'MaxFragments=2, FragmentDelimiter=" … "'
)
_GERMAN = cast(literal("german"), REGCONFIG)
_SIMPLE = cast(literal("simple"), REGCONFIG)
# the conversion again, joined by its key for the files that passed the sight (RA5-2)
_RANKED = aliased(AttachmentConversion, name="ranked_conversion")


@dataclass(frozen=True, slots=True)
class FileScope:
    org_id: uuid.UUID
    readable: Select[uuid.UUID]  # spaces the actor may read (SQL)
    drafts: Select[uuid.UUID]  # spaces where it may see drafts (SQL)


@dataclass(frozen=True, slots=True)
class FileHit:
    """A converted file (`id`: the attachment's) on its page. `snippet`: plain text
    with the matches between `⟦` and `⟧`."""

    id: uuid.UUID
    page_id: uuid.UUID
    page_title: str
    filename: str
    space_id: uuid.UUID
    space_name: str
    snippet: str
    score: float


def _query(q: str) -> ColumnElement[object]:
    return func.websearch_to_tsquery(_GERMAN, q).op("||")(func.websearch_to_tsquery(_SIMPLE, q))


class FileSearchRepository:
    def __init__(self, session: AsyncSession, scope: FileScope) -> None:
        self.session = session
        self.scope = scope

    def _sight(self, space_id: uuid.UUID | None, ai: DataLocation | None) -> ColumnElement[bool]:
        """What the scope sees of `Attachment` joined to its `Page`."""
        sight = [
            Attachment.org_id == self.scope.org_id,
            page_seen(self.scope.org_id, self.scope.readable, self.scope.drafts),
        ]
        if ai is not None:
            sight.append(ai_readable(Attachment, self.scope.org_id, ai))
        if space_id is not None:
            sight.append(Page.space_id == space_id)
        return and_(*sight)

    def seen(
        self, *, space_id: uuid.UUID | None, ai: DataLocation | None
    ) -> Select[uuid.UUID, int]:
        """The converted files the scope sees, with the version of their text."""
        conversion = AttachmentConversion
        return (
            select(conversion.attachment_id.label("id"), conversion.version.label("version"))
            .join(Attachment, Attachment.id == conversion.attachment_id)
            .join(Page, Page.id == Attachment.page_id)
            .where(conversion.org_id == self.scope.org_id, self._sight(space_id, ai))
        )

    def ranked(
        self, q: str, *, space_id: uuid.UUID | None, ai: DataLocation | None
    ) -> Select[tuple[uuid.UUID, float]]:
        """The matching files the scope sees, with their score (unordered); with
        `ai`, only those AI may read at that location. The text match runs first, as
        a materialised step on its own table that selects ids only (so its GIN index
        serves it whatever the planner guesses of the rights); the page's sight is
        joined to it, and only the files that passed are ranked (review M5 RA5-2: no
        work, and so no time, for what she may not see). A query with no positive
        term (`-wort` alone) matches nothing here: the index could not serve it, and
        every conversion would be read. The whole statement asks that too: a plan that
        hashes the conversions reads them before it finds the first step empty."""
        query = _query(q)
        positive = func.querytree(query) != "T"
        conversion = AttachmentConversion
        matched = (
            select(conversion.attachment_id.label("id"))
            .where(
                conversion.org_id == self.scope.org_id,
                positive,
                conversion.search_tsv.op("@@")(query),
            )
            .cte("matched")
            .prefix_with("MATERIALIZED")
        )
        score: ColumnElement[float] = cast(func.ts_rank_cd(_RANKED.search_tsv, query), Float)
        return (
            select(matched.c.id, score.label("score"))
            .join(Attachment, Attachment.id == matched.c.id)
            .join(Page, Page.id == Attachment.page_id)
            .join(_RANKED, _RANKED.attachment_id == matched.c.id)
            .where(positive, self._sight(space_id, ai))
        )

    async def ranks(
        self, q: str, *, space_id: uuid.UUID | None, limit: int, ai: DataLocation | None = None
    ) -> list[tuple[uuid.UUID, float]]:
        """The best ids and scores alone."""
        inner = self.ranked(q, space_id=space_id, ai=ai).subquery()
        best = select(inner.c.id, inner.c.score).order_by(inner.c.score.desc(), inner.c.id)
        return [(row[0], row[1]) for row in await self.session.execute(best.limit(limit))]

    async def named(
        self, q: str, ids: list[uuid.UUID], *, ai: DataLocation | None = None
    ) -> list[FileHit]:
        """The files of `ids` the scope sees, in no order, without a score."""
        top = (
            select(Attachment.id.label("id"), literal(0.0).label("score"))
            .join(Page, Page.id == Attachment.page_id)
            .where(self._sight(None, ai), Attachment.id.in_(ids))
        )
        return await self._hits(q, top.subquery())

    async def hits(
        self,
        q: str,
        *,
        space_id: uuid.UUID | None,
        after: tuple[float, uuid.UUID] | None,
        limit: int,
        ai: DataLocation | None = None,
    ) -> list[FileHit]:
        """Best first, below `after` (score, id)."""
        inner = self.ranked(q, space_id=space_id, ai=ai).subquery()
        best = select(inner.c.id, inner.c.score)
        if after is not None:
            best = best.where(
                or_(
                    inner.c.score < after[0],
                    and_(inner.c.score == after[0], inner.c.id > after[1]),
                )
            )
        return await self._hits(
            q, best.order_by(inner.c.score.desc(), inner.c.id).limit(limit).subquery()
        )

    async def _hits(self, q: str, top: Subquery) -> list[FileHit]:
        conversion = AttachmentConversion
        searched = func.left(func.coalesce(conversion.markdown, ""), conversion.search_chars)
        snippet = func.ts_headline(_GERMAN, searched, _query(q), _HEADLINE)
        stmt = (
            select(
                Attachment.id,
                Attachment.page_id,
                Page.title,
                Attachment.filename,
                Page.space_id,
                Space.name,
                snippet,
                top.c.score,
            )
            .join(top, top.c.id == Attachment.id)
            .join(conversion, conversion.attachment_id == Attachment.id)
            .join(Page, Page.id == Attachment.page_id)
            .join(Space, Space.id == Page.space_id)
            .order_by(top.c.score.desc(), Attachment.id)
        )
        rows = (await self.session.execute(stmt)).all()
        return [FileHit(*row) for row in rows]
