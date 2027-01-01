"""Boards of a space (spec 2026-12-30-whiteboard). Whoever reads the space reads its boards
(`board.read`), its authors make and change them (`board.edit`), its moderators lock them for
AI and delete those of others (`board.moderate`). One a person may not see, a deleted one and
every one while the organisation's switch is off answer like an unknown id."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, member_space_ids, require, visible_space_ids
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, NotFound
from app.core.pagination import (
    Page,
    PageParams,
    decode_cursor,
    decode_id_cursor,
    encode_cursor,
    id_page,
)
from app.modules.audit.recorder import record
from app.modules.boards.live import announce
from app.modules.boards.models import MAX_BOARDS, Board
from app.modules.boards.repository import BoardRepository
from app.modules.boards.switch_repository import BoardSwitchRepository


def board_not_found() -> NotFound:
    return NotFound(code="board.not_found")


@dataclass(frozen=True, slots=True)
class BoardView:
    board: Board
    elements: int  # what lies on it, connections not counted
    space_name: str = ""  # where boards of several spaces stand together


class BoardService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session, self.clock = session, clock

    def _repo(self, actor: Actor) -> BoardRepository:
        return BoardRepository(self.session, actor.org_id)

    async def _switched_on(self, actor: Actor) -> None:
        if not await BoardSwitchRepository(self.session, actor.org_id).is_on():
            raise board_not_found()

    async def list_for(
        self, actor: Actor, space_id: uuid.UUID, params: PageParams
    ) -> Page[BoardView]:
        await self._switched_on(actor)
        await require(self.session, actor, Action.BOARD_READ, space_id)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).page([space_id], after, params.limit + 1)
        counts = await self._repo(actor).elements([b.id for b in rows])
        views = [BoardView(b, counts.get(b.id, 0)) for b in rows]
        return id_page(views, params.limit, lambda view: view.board.id)

    async def overview(self, actor: Actor, params: PageParams) -> Page[BoardView]:
        """The boards of every space the actor belongs to, the one changed last first; never
        by admin power."""
        await self._switched_on(actor)
        after = decode_cursor(params.cursor) if params.cursor else None
        repo = self._repo(actor)
        rows = await repo.latest(member_space_ids(actor), after, params.limit + 1)
        shown = rows[: params.limit]
        counts = await repo.elements([board.id for board, _ in shown])
        views = [BoardView(board, counts.get(board.id, 0), name) for board, name in shown]
        last = shown[-1][0] if len(rows) > params.limit else None
        cursor = encode_cursor(last.updated_at, last.id) if last else None
        return Page[BoardView](items=views, next_cursor=cursor)

    async def create(self, actor: Actor, space_id: uuid.UUID, title: str) -> Board:
        await self._switched_on(actor)
        await require(self.session, actor, Action.BOARD_EDIT, space_id)
        board = Board(
            org_id=actor.org_id,
            space_id=space_id,
            title=title,
            created_by_type=actor.principal.type,
            created_by_id=actor.principal.id,
        )
        await self._room(actor, space_id)
        made = await self._repo(actor).add(board)
        await record(self.session, actor, "board.created", "board", made.id, _where(made))
        await announce(self.session, actor, made)
        return made

    async def _room(self, actor: Actor, space_id: uuid.UUID) -> None:
        if not await self._repo(actor).lock_space(space_id):
            raise NotFound(code="space.not_found")
        if await self._repo(actor).count(space_id) >= MAX_BOARDS:
            raise Conflict(f"At most {MAX_BOARDS} boards per space", code="board.limit")

    async def reach(
        self,
        actor: Actor,
        board_id: uuid.UUID,
        action: Action = Action.BOARD_READ,
        *,
        lock: bool = False,
        deleted: bool = False,
    ) -> Board:
        """The board for someone who may do `action` in its space: unseen 404, else 403. An
        admin outside the space is audited (`require`)."""
        await self._switched_on(actor)
        spaces = visible_space_ids(actor)
        board = await self._repo(actor).find(board_id, spaces, deleted=deleted)
        if board is None:
            raise board_not_found()
        try:
            await require(self.session, actor, action, board.space_id)
        except NotFound:
            raise board_not_found() from None
        if lock:
            board = await self._repo(actor).find(board_id, spaces, lock=True, deleted=deleted)
            if board is None:  # deleted, or brought back, meanwhile
                raise board_not_found()
        return board

    async def update(
        self,
        actor: Actor,
        board_id: uuid.UUID,
        version: int,
        *,
        title: str | None = None,
        no_ai: bool | None = None,
    ) -> Board:
        """`None` leaves a field as it is; the lock for AI needs `board.moderate`."""
        action = Action.BOARD_EDIT if no_ai is None else Action.BOARD_MODERATE
        board = await self.reach(actor, board_id, action, lock=True)
        _at(board, version)
        locks = no_ai is not None and no_ai != board.no_ai
        if not locks and title in (None, board.title):
            return board
        if title is not None:
            board.title = title
        if no_ai is not None:
            board.no_ai = no_ai
        board.version += 1
        await self.session.flush()
        if locks:
            details = _where(board) | {"no_ai": board.no_ai}
            await record(self.session, actor, "board.ai_lock_set", "board", board.id, details)
        await announce(self.session, actor, board)
        return board

    async def delete(self, actor: Actor, board_id: uuid.UUID, version: int) -> None:
        board = await self.reach(actor, board_id, Action.BOARD_EDIT, lock=True)
        await self._ones_own(actor, board)
        _at(board, version)
        board.deleted_at = self.clock.now()
        board.version += 1
        await self.session.flush()
        await record(self.session, actor, "board.deleted", "board", board.id, _where(board))
        await announce(self.session, actor, board)

    async def restore(self, actor: Actor, board_id: uuid.UUID) -> Board:
        """The way back within 30 days, for whoever could have deleted it."""
        board = await self.reach(actor, board_id, Action.BOARD_EDIT, deleted=True)
        await self._ones_own(actor, board)
        await self._room(actor, board.space_id)  # the space before the board, as `create`
        board = await self.reach(actor, board_id, Action.BOARD_EDIT, deleted=True, lock=True)
        board.deleted_at = None
        board.version += 1
        await self.session.flush()
        await record(self.session, actor, "board.restored", "board", board.id, _where(board))
        await announce(self.session, actor, board)
        return board

    async def _ones_own(self, actor: Actor, board: Board) -> None:
        maker = (board.created_by_type, board.created_by_id)
        if maker != (actor.principal.type, actor.principal.id):
            await require(self.session, actor, Action.BOARD_MODERATE, board.space_id)


def _at(board: Board, version: int) -> None:
    if board.version != version:
        raise Conflict(code="board.version_conflict", details={"current_version": board.version})


def _where(board: Board) -> dict[str, object]:
    return {"space_id": str(board.space_id)}
