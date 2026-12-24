"""The kinds of things a search finds, each asked the same three ways for one actor and
one input: `find` (full text, a page of hits), `ranks` (full text, the best ids alone)
and `named` (the hits of some ids), plus `seen`, everything of the kind the actor may
find at all, narrowed alike (None for messages, which are found by their words only,
plan M5 rest decision 14). The rights live in each kind's own search, never here."""

import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.messaging.search import MessageHit, MessageSearch
from app.modules.search.fusion import HitType
from app.modules.search.page_search import PageSearch, SearchHit
from app.modules.tickets.search import TicketHit, TicketSearch
from app.modules.wiki.file_search import FileHit, FileSearch

HIT_TYPES: tuple[HitType, ...] = ("page", "message", "ticket", "file")
AnyHit = SearchHit | MessageHit | TicketHit | FileHit


@dataclass(frozen=True, slots=True)
class Kind:
    type: HitType
    find: Callable[..., Awaitable[Sequence[AnyHit]]]  # after=, limit=
    ranks: Callable[..., Awaitable[list[tuple[uuid.UUID, float]]]]  # limit=
    named: Callable[[list[uuid.UUID]], Awaitable[Sequence[AnyHit]]]
    seen: Select[uuid.UUID, int] | None


def id_of(hit: AnyHit) -> uuid.UUID:
    return hit.message_id if isinstance(hit, MessageHit) else hit.id


def kinds(
    session: AsyncSession,
    actor: Actor,
    q: str,
    types: Sequence[HitType],
    *,
    space_id: uuid.UUID | None = None,
    tag_ids: Sequence[uuid.UUID] = (),
    ai: DataLocation | None = None,
) -> list[Kind]:
    """Tags narrow to pages and tickets: messages and files carry none. With `ai`, only
    what AI may read at that location: spaces by their policy, nothing locked."""
    sight: dict[str, Any] = {}  # of every statement
    if ai is not None:
        sight["within"] = ai_space_ids(actor.org_id, ai)
    file_sight = sight | ({"ai_location": ai} if ai is not None else {})
    plain: dict[str, Any] = {"space_id": space_id}
    tagged = plain | {"tag_ids": tag_ids}
    out: list[Kind] = []
    for type_ in dict.fromkeys(types):
        search: Any
        if type_ == "message":
            if not tag_ids and ai is None:
                messages = MessageSearch(session)
                out.append(
                    Kind(
                        type_,
                        partial(messages.find, actor, q, **plain),
                        partial(messages.ranks, actor, q, **plain),
                        partial(messages.named, actor, q),
                        None,
                    )
                )
            continue
        if type_ == "file":
            if tag_ids:
                continue
            search, narrow, seen_by = FileSearch(session), plain, file_sight
        else:
            search = PageSearch(session) if type_ == "page" else TicketSearch(session)
            narrow, seen_by = tagged, sight
        out.append(
            Kind(
                type_,
                partial(search.find, actor, q, **narrow, **seen_by),
                partial(search.ranks, actor, q, **narrow, **seen_by),
                partial(search.named, actor, q, **seen_by),
                search.seen(actor, **narrow, **seen_by),
            )
        )
    return out
