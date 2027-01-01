"""Boards of a space, one board, what lies on it, and the organisation's switch."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.boards.item_schemas import BoardChanges, BoardItemsOut
from app.modules.boards.items import BoardItemService
from app.modules.boards.schemas import (
    BoardCreate,
    BoardFound,
    BoardListed,
    BoardSettingsIn,
    BoardSettingsOut,
    BoardUpdate,
    WhiteboardOut,
)
from app.modules.boards.service import BoardService
from app.modules.boards.shown import shown
from app.modules.boards.switch import BoardSwitchService

all_boards = APIRouter(prefix="/boards", tags=["boards"])
space_boards = APIRouter(prefix="/spaces/{space_id}/boards", tags=["boards"])
boards = APIRouter(prefix="/boards/{board_id}", tags=["boards"])
board_settings = APIRouter(prefix="/admin/board-settings", tags=["boards"])


@all_boards.get("", response_model=Page[BoardFound])
async def list_all_boards(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[BoardFound]:
    """The boards of every space one belongs to, the one changed last first."""
    page = await BoardService(session).overview(actor, params)
    items = [BoardFound.seen(view) for view in page.items]
    return Page[BoardFound](items=items, next_cursor=page.next_cursor)


@space_boards.get("", response_model=Page[BoardListed])
async def list_boards(
    space_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[BoardListed]:
    page = await BoardService(session).list_for(actor, space_id, params)
    items = [BoardListed.seen(view) for view in page.items]
    return Page[BoardListed](items=items, next_cursor=page.next_cursor)


@space_boards.post("", response_model=WhiteboardOut, status_code=201)
async def create_board(
    space_id: uuid.UUID, body: BoardCreate, actor: ActorDep, session: SessionDep
) -> WhiteboardOut:
    return WhiteboardOut.of(await BoardService(session).create(actor, space_id, body.title))


@boards.get("", response_model=WhiteboardOut)
async def get_board(board_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> WhiteboardOut:
    return WhiteboardOut.of(await BoardService(session).reach(actor, board_id))


@boards.patch("", response_model=WhiteboardOut)
async def update_board(
    board_id: uuid.UUID, body: BoardUpdate, actor: ActorDep, session: SessionDep
) -> WhiteboardOut:
    service = BoardService(session)
    board = await service.update(actor, board_id, body.version, title=body.title, no_ai=body.no_ai)
    return WhiteboardOut.of(board)


@boards.delete("", status_code=204)
async def delete_board(
    board_id: uuid.UUID, version: int, actor: ActorDep, session: SessionDep
) -> Response:
    """One's own with `board.edit`, another person's with `board.moderate`."""
    await BoardService(session).delete(actor, board_id, version)
    return Response(status_code=204)


@boards.post("/restore", response_model=WhiteboardOut)
async def restore_board(board_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> WhiteboardOut:
    """Takes a deletion back, within 30 days."""
    return WhiteboardOut.of(await BoardService(session).restore(actor, board_id))


@boards.get("/items", response_model=BoardItemsOut)
async def list_board_items(
    board_id: uuid.UUID,
    actor: ActorDep,
    session: SessionDep,
    since: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
    live: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> BoardItemsOut:
    """What changed after the revision `since`, oldest change first, deleted items by their
    id. `live=true` leaves those out, for the first look at a board; whoever used it asks for
    the changes since the first answer's `revision` next."""
    found = await BoardItemService(session).since(actor, board_id, since, limit, live=live)
    return await shown(session, actor, found)


@boards.post("/changes", response_model=BoardItemsOut)
async def change_board(
    board_id: uuid.UUID, body: BoardChanges, actor: ActorDep, session: SessionDep
) -> BoardItemsOut:
    """Makes, changes, deletes and restores items, all or none of them."""
    return await shown(
        session, actor, await BoardItemService(session).change(actor, board_id, body)
    )


@board_settings.get("", response_model=BoardSettingsOut)
async def get_board_settings(actor: ActorDep, session: SessionDep) -> BoardSettingsOut:
    return BoardSettingsOut.of(await BoardSwitchService(session).get(actor))


@board_settings.put("", response_model=BoardSettingsOut)
async def set_board_settings(
    body: BoardSettingsIn, actor: ActorDep, session: SessionDep
) -> BoardSettingsOut:
    return BoardSettingsOut.of(
        await BoardSwitchService(session).set(actor, body.enabled, body.version)
    )
