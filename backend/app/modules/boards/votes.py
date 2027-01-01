"""Voting on what lies on a board: whoever may read it may vote, people only. The board's row
is held, as for a change, so every voted element gets a revision of its own."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.core.access import Action, Actor
from app.core.errors import Forbidden, NotFound
from app.core.principal import PrincipalType
from app.modules.boards.item_models import BoardItem, ItemKind
from app.modules.boards.item_repository import BoardItemRepository
from app.modules.boards.items import Contents
from app.modules.boards.live import announce
from app.modules.boards.models import Board
from app.modules.boards.service import BoardService
from app.modules.boards.vote_models import OPPOSITE, VoteSymbol
from app.modules.boards.vote_repository import VoteRepository


class BoardVoteService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def vote(
        self,
        actor: Actor,
        board_id: uuid.UUID,
        item_id: uuid.UUID,
        symbol: VoteSymbol,
        *,
        on: bool,
    ) -> Contents:
        """A vote that is there already, or was never there, changes nothing."""
        if actor.principal.type != PrincipalType.USER:
            raise Forbidden()
        board = await BoardService(self.session).reach(actor, board_id, lock=True)
        items = BoardItemRepository(self.session, actor.org_id, board.id)
        item = (await items.named([item_id])).get(item_id)
        if item is None or item.deleted_at is not None or item.kind == ItemKind.CONNECTION:
            raise item_not_found()
        votes, person = VoteRepository(self.session, actor.org_id), actor.principal.id
        if on:
            changed = await votes.add(item_id, person, symbol)
            if (other := OPPOSITE.get(symbol)) is not None:
                changed |= await votes.remove(item_id, person, other)
        else:
            changed = await votes.remove(item_id, person, symbol)
        if changed:
            await self._seen(actor, board, [item])
        return Contents([item], board.revision)

    async def clear(self, actor: Actor, board_id: uuid.UUID) -> Contents:
        """For a new round: the votes of everybody go, for good."""
        board = await BoardService(self.session).reach(
            actor, board_id, Action.BOARD_EDIT, lock=True
        )
        voted = await VoteRepository(self.session, actor.org_id).clear(board.id)
        named = await BoardItemRepository(self.session, actor.org_id, board.id).named(voted)
        items = [item for item in named.values() if item.deleted_at is None]
        if items:
            await self._seen(actor, board, items)
        return Contents(items, board.revision)

    async def _seen(self, actor: Actor, board: Board, items: list[BoardItem]) -> None:
        for item in items:
            board.revision += 1
            item.revision = board.revision
        for row in (board, *items):
            flag_modified(row, "updated_at")  # written as it was: a vote changes no content
        await self.session.flush()
        await announce(self.session, actor, board)


def item_not_found() -> NotFound:
    return NotFound(code="board.item_not_found")
