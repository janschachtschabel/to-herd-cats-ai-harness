"""A person's favourites, and the names of what her browser says she opened last (the server
keeps no such list). Both follow the lists' rule: what she may read now, in spaces she
belongs to, never by admin power; anything else is left out or answers like an unknown id.

Nothing of it is audited or announced: it is nobody else's business."""

import uuid
from collections.abc import Collection

from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, draft_space_ids, member_space_ids, space_ids_with
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.pagination import Page as Paged
from app.core.pagination import PageParams, decode_id_cursor, encode_id_cursor
from app.core.principal import PrincipalType
from app.core.repository import advisory_xact_lock
from app.modules.favorites.models import Target, TargetKind
from app.modules.favorites.repository import FavoriteRepository, Reach
from app.modules.tickets.models import WorkItem
from app.modules.wiki.repository import page_seen

MAX_FAVORITES = 100


class FavoriteService:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        if actor.principal.type != PrincipalType.USER:
            raise Forbidden()
        self.session = session
        self.person = actor.principal.id
        self.repo = FavoriteRepository(session, actor.org_id, self.person)
        member = member_space_ids(actor)
        self.reach = Reach(
            pages=page_seen(actor.org_id, member, draft_space_ids(actor)),
            tickets=and_(
                WorkItem.org_id == actor.org_id,
                WorkItem.space_id.in_(member),
                WorkItem.space_id.in_(space_ids_with(actor, Action.TICKET_READ)),
            ),
        )

    async def page(self, params: PageParams) -> Paged[Target]:
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.repo.page(self.reach, after, params.limit + 1)
        shown = rows[: params.limit]
        more = encode_id_cursor(shown[-1][0]) if len(rows) > params.limit else None
        return Paged[Target](items=[target for _, target in shown], next_cursor=more)

    async def named(
        self, pages: Collection[uuid.UUID], tickets: Collection[uuid.UUID]
    ) -> list[Target]:
        return [
            *await self.repo.named(self.reach, TargetKind.PAGE, pages),
            *await self.repo.named(self.reach, TargetKind.TICKET, tickets),
        ]

    async def keep(self, kind: TargetKind, id_: uuid.UUID) -> None:
        """Keeping what is kept already changes nothing."""
        if not await self.repo.named(self.reach, kind, [id_]):
            raise NotFound(code="favorites.not_found")
        await advisory_xact_lock(self.session, f"favorites:{self.person}")
        if await self.repo.has(kind, id_):
            return
        if await self.repo.count(self.reach) >= MAX_FAVORITES:
            raise Conflict(code="favorites.limit", details={"limit": MAX_FAVORITES})
        await self.repo.add(kind, id_)

    async def let_go(self, kind: TargetKind, id_: uuid.UUID) -> None:
        """Always possible, also for what she may not read any more."""
        await self.repo.remove(kind, id_)
