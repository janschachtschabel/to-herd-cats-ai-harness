"""One's own favourites, and the names of what one opened last."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.favorites.models import TargetKind
from app.modules.favorites.schemas import NamedQuery, QuickTargetOut
from app.modules.favorites.service import FavoriteService

favorites = APIRouter(prefix="/favorites", tags=["favorites"])
quick_access = APIRouter(prefix="/quick-access", tags=["favorites"])


@favorites.get("", response_model=Page[QuickTargetOut])
async def list_favorites(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[QuickTargetOut]:
    """Kept last first; without what one may not read (any more)."""
    page = await FavoriteService(session, actor).page(params)
    items = [QuickTargetOut.model_validate(target) for target in page.items]
    return Page[QuickTargetOut](items=items, next_cursor=page.next_cursor)


@favorites.put("/{kind}/{target_id}", status_code=204)
async def keep_favorite(
    kind: TargetKind, target_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    await FavoriteService(session, actor).keep(kind, target_id)
    return Response(status_code=204)


@favorites.delete("/{kind}/{target_id}", status_code=204)
async def let_favorite_go(
    kind: TargetKind, target_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    await FavoriteService(session, actor).let_go(kind, target_id)
    return Response(status_code=204)


@quick_access.get("", response_model=list[QuickTargetOut])
async def name_targets(
    asked: Annotated[NamedQuery, Query()], actor: ActorDep, session: SessionDep
) -> list[QuickTargetOut]:
    """The titles of those of the pages and tickets one may read now, in no order. Nothing
    of the question is kept."""
    found = await FavoriteService(session, actor).named(asked.page, asked.ticket)
    return [QuickTargetOut.model_validate(target) for target in found]
