"""The SQL of the search in messages (plan M3 task 9), for `search.py`.

Rights are part of the one statement, for every kind of conversation at once:
`visible_conversations` (channels through the spaces the actor may read, direct
messages through taking part, page threads through the page's visibility, ticket
threads through the ticket's space). An admin's
inspection of a DM gives no access here. Deleted and system messages are never
matched (`message.search_tsv`, partial index). Ranked like page content (German
stems or words as written, cover density); ties by id; snippets only for the
returned rows. `ranks` and `named` serve the combined search (`search/hybrid.py`), where
messages are found by their words alone.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import (
    ColumnElement,
    Float,
    Select,
    Subquery,
    and_,
    cast,
    func,
    literal,
    literal_column,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import REGCONFIG
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.models import Conversation, ConversationKind, Message, MessageKind
from app.modules.messaging.repository import ConversationScope, visible_conversations
from app.modules.messaging.ticket_hooks import ticket_hooks
from app.modules.users.models import User

START, STOP = "⟦", "⟧"
_HEADLINE = (
    f"StartSel={START}, StopSel={STOP}, MaxWords=30, MinWords=12, "
    'MaxFragments=2, FragmentDelimiter=" … "'
)
_GERMAN = cast(literal("german"), REGCONFIG)
_SIMPLE = cast(literal("simple"), REGCONFIG)


@dataclass(frozen=True, slots=True)
class MessageHit:
    message_id: uuid.UUID
    parent_id: uuid.UUID | None
    conversation_id: uuid.UUID
    conversation_kind: ConversationKind
    conversation_name: str | None
    space_id: uuid.UUID | None
    page_id: uuid.UUID | None
    ticket_number: int | None
    author_id: uuid.UUID | None
    author_name: str | None
    created_at: datetime
    snippet: str
    score: float
    kind: MessageKind  # `mail`: posted by the mail intake, no author (review R15a-4)


def searchable() -> ColumnElement[bool]:
    """The messages the search index holds (`ix_message_search_text`'s predicate, as
    literals, so every plan can use the partial index): a person's and a mail (plan
    M11 task 15a)."""
    return and_(
        Message.kind.in_(
            [literal_column(f"'{k.value}'") for k in (MessageKind.HUMAN, MessageKind.MAIL)]
        ),
        Message.deleted_at.is_(None),
    )


def _query(q: str) -> ColumnElement[object]:
    return func.websearch_to_tsquery(_GERMAN, q).op("||")(func.websearch_to_tsquery(_SIMPLE, q))


class MessageSearchRepository:
    def __init__(self, session: AsyncSession, scope: ConversationScope) -> None:
        self.session = session
        self.scope = scope

    def _seen(self, space_id: uuid.UUID | None) -> ColumnElement[bool]:
        seen = select(Conversation.id).where(visible_conversations(self.scope))
        if space_id is not None:
            seen = seen.where(Conversation.space_id == space_id)
        return and_(
            Message.org_id == self.scope.org_id, searchable(), Message.conversation_id.in_(seen)
        )

    def _ranked(self, q: str, space_id: uuid.UUID | None) -> Select[uuid.UUID, float]:
        query = _query(q)
        score: ColumnElement[float] = cast(func.ts_rank_cd(Message.search_tsv, query), Float)
        return select(Message.id.label("id"), score.label("score")).where(
            self._seen(space_id), Message.search_tsv.op("@@")(query)
        )

    async def ranks(
        self, q: str, *, space_id: uuid.UUID | None, limit: int
    ) -> list[tuple[uuid.UUID, float]]:
        """The best ids and scores alone."""
        inner = self._ranked(q, space_id).subquery()
        best = select(inner.c.id, inner.c.score).order_by(inner.c.score.desc(), inner.c.id)
        return [(row[0], row[1]) for row in await self.session.execute(best.limit(limit))]

    async def named(self, q: str, ids: list[uuid.UUID]) -> list[MessageHit]:
        """The messages of `ids` the actor may see, in no order, without a score."""
        top = select(Message.id.label("id"), literal(0.0).label("score")).where(
            self._seen(None), Message.id.in_(ids)
        )
        return await self._hits(q, top.subquery())

    async def messages(
        self,
        q: str,
        *,
        space_id: uuid.UUID | None,
        after: tuple[float, uuid.UUID] | None,
        limit: int,
    ) -> list[MessageHit]:
        """Best first; with `space_id`, only conversations of that space."""
        inner = self._ranked(q, space_id).subquery()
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

    async def _hits(self, q: str, top: Subquery) -> list[MessageHit]:
        snippet = func.ts_headline(_GERMAN, Message.body_md, _query(q), _HEADLINE)
        stmt = (
            select(
                Message.id,
                Message.parent_id,
                Conversation.id,
                Conversation.kind,
                Conversation.name,
                Conversation.space_id,
                Conversation.page_id,
                ticket_hooks().number(Conversation.work_item_id),
                Message.author_id,
                User.name,
                Message.created_at,
                snippet,
                top.c.score,
                Message.kind,
            )
            .join(top, top.c.id == Message.id)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .outerjoin(User, User.id == Message.author_id)
            .order_by(top.c.score.desc(), Message.id)
        )
        rows = (await self.session.execute(stmt)).all()
        return [MessageHit(*tuple(row)) for row in rows]
