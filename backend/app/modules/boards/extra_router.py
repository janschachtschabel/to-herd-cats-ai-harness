"""Votes and pictures on a board."""

import asyncio
import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict

from app.core import jpeg, virus_scan
from app.core.permissions import Action
from app.core.security_headers import API_POLICY
from app.core.uploads import spool
from app.modules.auth.deps import ActorDep, SessionDep, SettingsDep
from app.modules.auth.write_limits import UPLOAD
from app.modules.boards.images import IMAGE_MAX_BYTES, BoardImageService, clean
from app.modules.boards.item_models import ItemKind
from app.modules.boards.item_schemas import BoardItemsOut, ItemMade, Layer, Place, Size
from app.modules.boards.service import BoardService
from app.modules.boards.shown import shown
from app.modules.boards.vote_models import VoteSymbol
from app.modules.boards.votes import BoardVoteService

board_extras = APIRouter(prefix="/boards/{board_id}", tags=["boards"])

_JPEG_BODY = {
    "requestBody": {
        "required": True,
        "content": {jpeg.MIME: {"schema": {"type": "string", "format": "binary"}}},
    }
}


class ImagePlace(BaseModel):
    """Where the picture lies. What it shows is said in a change of its own: words have no
    place in an address."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    x: Place = 0
    y: Place = 0
    w: Size = 200
    h: Size = 200
    z: Layer = 0


@board_extras.put("/items/{item_id}/votes/{symbol}", response_model=BoardItemsOut)
async def vote(
    board_id: uuid.UUID,
    item_id: uuid.UUID,
    symbol: VoteSymbol,
    actor: ActorDep,
    session: SessionDep,
) -> BoardItemsOut:
    """One's own vote on an element; `up` takes the place of `down` and the other way round.
    Whoever reads the board may vote."""
    found = await BoardVoteService(session).vote(actor, board_id, item_id, symbol, on=True)
    return await shown(session, actor, found)


@board_extras.delete("/items/{item_id}/votes/{symbol}", response_model=BoardItemsOut)
async def take_vote_back(
    board_id: uuid.UUID,
    item_id: uuid.UUID,
    symbol: VoteSymbol,
    actor: ActorDep,
    session: SessionDep,
) -> BoardItemsOut:
    found = await BoardVoteService(session).vote(actor, board_id, item_id, symbol, on=False)
    return await shown(session, actor, found)


@board_extras.delete("/votes", response_model=BoardItemsOut)
async def clear_votes(board_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> BoardItemsOut:
    """Every vote of everybody goes, for a new round; there is no way back."""
    return await shown(session, actor, await BoardVoteService(session).clear(actor, board_id))


@board_extras.post(
    "/images", response_model=BoardItemsOut, openapi_extra=_JPEG_BODY, dependencies=UPLOAD
)
async def add_board_image(
    board_id: uuid.UUID,
    place: Annotated[ImagePlace, Query()],
    request: Request,
    actor: ActorDep,
    session: SessionDep,
    settings: SettingsDep,
) -> BoardItemsOut:
    """A JPEG of at most 1 MiB and 2,000 pixels a side (415 `board.image_type`, 422
    `board.image_too_large`), without its metadata, and the element that shows it."""
    await BoardService(session).reach(actor, board_id, Action.BOARD_EDIT)
    await session.commit()  # nothing held while the body arrives
    with await spool(request.stream(), IMAGE_MAX_BYTES, code="board.image_bytes") as body:
        await virus_scan.scan(settings, body.chunks())
        raw = b"".join([chunk async for chunk in body.chunks()])
    data = await asyncio.to_thread(clean, raw)
    item = ItemMade(kind=ItemKind.IMAGE, **place.model_dump())
    return await shown(
        session, actor, await BoardImageService(session).add(actor, board_id, item, data)
    )


@board_extras.get(
    "/images/{item_id}", response_class=Response, responses={200: {"content": {jpeg.MIME: {}}}}
)
async def read_board_image(
    board_id: uuid.UUID,
    item_id: uuid.UUID,
    actor: ActorDep,
    session: SessionDep,
    if_none_match: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> Response:
    """An element's picture never changes: the browser keeps it, and asks each time whether
    she may still see it (304)."""
    tag = f'"{item_id}"'
    headers = {
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": f"{API_POLICY}; sandbox",
        "Cache-Control": "private, no-cache",
        "ETag": tag,
    }
    pictures = BoardImageService(session)
    if if_none_match is not None and tag in if_none_match:  # a proxy may have made it `W/"…"`
        await pictures.reach(actor, board_id, item_id)
        return Response(status_code=304, headers=headers)
    data = await pictures.read(actor, board_id, item_id)
    return Response(data, media_type=jpeg.MIME, headers=headers)
