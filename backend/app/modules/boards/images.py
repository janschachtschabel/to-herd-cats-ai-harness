"""Pictures on a board: one comes with its element in one step, and is read by whoever reads
the board."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import jpeg
from app.core.access import Actor
from app.core.errors import AppError, Conflict, ValidationFailed
from app.modules.boards.image_models import BoardImage
from app.modules.boards.item_repository import BoardItemRepository
from app.modules.boards.item_schemas import ItemMade
from app.modules.boards.items import BoardItemService, Contents
from app.modules.boards.service import BoardService
from app.modules.boards.votes import item_not_found

IMAGE_MAX_BYTES = 1024 * 1024
MAX_SIDE = 2_000  # pixels; the browser scales to fewer
# Of one board in the database: a deleted one stays there until it can no longer come back.
MAX_KEPT = 200


class ImageTypeRefused(AppError):
    status_code = 415
    code = "board.image_type"


def clean(data: bytes) -> bytes:
    try:
        return jpeg.clean(data, MAX_SIDE)
    except jpeg.NotAJpeg:
        raise ImageTypeRefused() from None
    except jpeg.TooManyPixels:
        raise ValidationFailed(code="board.image_too_large") from None


class BoardImageService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, actor: Actor, board_id: uuid.UUID, item: ItemMade, data: bytes) -> Contents:
        made = await BoardItemService(self.session).make(actor, board_id, item)  # holds the board
        items = BoardItemRepository(self.session, actor.org_id, board_id)
        if await items.pictures_kept() >= MAX_KEPT:
            raise Conflict(code="board.images_kept", details={"images": MAX_KEPT})
        self.session.add(BoardImage(org_id=actor.org_id, item_id=item.id, data=data))
        await self.session.flush()
        return made

    async def reach(self, actor: Actor, board_id: uuid.UUID, item_id: uuid.UUID) -> None:
        """Whether she may see the picture now, without loading it."""
        board = await BoardService(self.session).reach(actor, board_id)
        items = BoardItemRepository(self.session, actor.org_id, board.id)
        if not await items.has_picture(item_id):
            raise item_not_found()

    async def read(self, actor: Actor, board_id: uuid.UUID, item_id: uuid.UUID) -> bytes:
        board = await BoardService(self.session).reach(actor, board_id)
        items = BoardItemRepository(self.session, actor.org_id, board.id)
        data = await items.picture(item_id)
        if data is None:
            raise item_not_found()
        return data
