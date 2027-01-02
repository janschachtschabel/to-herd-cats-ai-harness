"""What lies on a board: reading it, whole or since a revision, and changing it.

A change holds the board's row, so the changes of a board come one after the other and each
changed item gets a revision of its own. It goes by an item's `version`: one somebody changed
or deleted meanwhile refuses the whole change (409 `board.item_conflict` with the ids)."""

import uuid
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.authorship import Authorship, acting
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, ValidationFailed
from app.modules.boards.item_models import (
    MAX_CONNECTIONS,
    MAX_ELEMENTS,
    MAX_IMAGES,
    BoardItem,
    ItemKind,
)
from app.modules.boards.item_repository import BoardItemRepository
from app.modules.boards.item_schemas import (
    ONLY_FRAMES,
    WORDS_REFUSED,
    BoardChanges,
    ItemChange,
    ItemMade,
    ItemRef,
    fitting,
)
from app.modules.boards.live import announce
from app.modules.boards.models import Board
from app.modules.boards.service import BoardService


@dataclass(frozen=True, slots=True)
class Contents:
    items: list[BoardItem]
    revision: int  # the board's
    more: bool = False


class BoardItemService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session, self.clock = session, clock

    async def since(
        self, actor: Actor, board_id: uuid.UUID, revision: int, limit: int, *, live: bool
    ) -> Contents:
        board = await BoardService(self.session).reach(actor, board_id)
        at = board.revision  # before the items are read: never ahead of them
        items = BoardItemRepository(self.session, actor.org_id, board.id)
        rows = await items.after(revision, limit + 1, live=live)
        return Contents(rows[:limit], at, more=len(rows) > limit)

    async def change(
        self,
        actor: Actor,
        board_id: uuid.UUID,
        changes: BoardChanges,
        *,
        by: Authorship | None = None,
        suggested: bool = False,
    ) -> Contents:
        board = await BoardService(self.session).reach(
            actor, board_id, Action.BOARD_EDIT, lock=True
        )
        work = _Change(self.session, actor, board, self.clock)
        await work.update(changes.update)
        await work.delete(changes.delete)  # before what is made: its room counts
        await work.restore(changes.restore)
        await work.create(changes.create, by=by, suggested=suggested)
        await self.session.flush()
        if work.touched:
            await announce(self.session, acting(actor, by), board)
        return Contents(list(work.touched.values()), board.revision)

    async def make(self, actor: Actor, board_id: uuid.UUID, item: ItemMade) -> Contents:
        """One item of the actor's own, of a kind no change can name (`images.py`)."""
        board = await BoardService(self.session).reach(
            actor, board_id, Action.BOARD_EDIT, lock=True
        )
        work = _Change(self.session, actor, board, self.clock)
        await work.create([item])
        await self.session.flush()
        await announce(self.session, actor, board)
        return Contents(list(work.touched.values()), board.revision)


class _Change:
    """One change under the board's lock."""

    def __init__(self, session: AsyncSession, actor: Actor, board: Board, clock: Clock) -> None:
        self.session, self.actor, self.board, self.clock = session, actor, board, clock
        self.items = BoardItemRepository(session, actor.org_id, board.id)
        self.touched: dict[uuid.UUID, BoardItem] = {}

    def _next(self) -> int:
        self.board.revision += 1
        return self.board.revision

    def _touch(self, item: BoardItem) -> None:
        item.version += 1
        item.revision = self._next()
        self.touched[item.id] = item

    async def restore(self, ids: list[uuid.UUID]) -> None:
        """With an item come back the connections that went with it. One whose other end is
        gone meanwhile stays away: the way back is never refused for it."""
        if not ids:
            return
        await self.session.flush()
        found = await self.items.named(ids)
        if missing := [i for i in ids if i not in found]:
            raise _conflict(missing)
        gone = [found[i] for i in ids if found[i].deleted_at is not None]
        elements = {i.id: i for i in gone if i.kind != ItemKind.CONNECTION}
        went = {i: item.deleted_at for i, item in elements.items()}
        lines = {i.id: i for i in gone if i.kind == ItemKind.CONNECTION}
        for line in await self.items.connections_of(elements, deleted=True):
            if line.deleted_at in (went.get(_end(line.source_id)), went.get(_end(line.target_id))):
                lines[line.id] = line
        ends = {_end(end) for line in lines.values() for end in (line.source_id, line.target_id)}
        there = {i for i, item in (await self.items.named(ends)).items() if not item.deleted_at}
        there |= elements.keys()
        back = [c for c in lines.values() if {c.source_id, c.target_id} <= there]
        await self._room_for([ItemKind(item.kind) for item in (*elements.values(), *back)])
        for item in (*elements.values(), *back):
            item.deleted_at = None
            self._touch(item)

    async def create(
        self, new: Sequence[ItemMade], *, by: Authorship | None = None, suggested: bool = False
    ) -> None:
        if not new:
            return
        await self.session.flush()
        ids = [item.id for item in new]
        await self._free(ids)
        await self._room_for([item.kind for item in new])
        elements = [item for item in new if item.kind != ItemKind.CONNECTION]
        connections = [item for item in new if item.kind == ItemKind.CONNECTION]
        try:
            async with self.session.begin_nested():
                await self._add(elements, by, suggested)
                await self._joinable((c.source_id, c.target_id) for c in connections)
                await self._add(connections, by, suggested)
        except IntegrityError:  # the same id at the same moment on another board
            await self._free(ids)
            raise

    async def _free(self, ids: list[uuid.UUID]) -> None:
        if taken := await self.items.taken(ids):
            raise Conflict(code="board.item_exists", details={"ids": [str(i) for i in taken]})

    async def _add(self, new: list[ItemMade], by: Authorship | None, suggested: bool) -> None:
        author = by.principal if by else self.actor.principal
        rows = [
            BoardItem(
                **item.model_dump(),
                org_id=self.board.org_id,
                board_id=self.board.id,
                author_type=author.type,
                author_id=author.id,
                run_id=by.run_id if by else None,
                suggested=suggested,
                version=1,
                revision=self._next(),
            )
            for item in new
        ]
        await self.items.add(rows)
        self.touched |= {row.id: row for row in rows}

    async def _joinable(self, ends: Iterable[tuple[uuid.UUID | None, uuid.UUID | None]]) -> None:
        wanted = {end for pair in ends for end in pair if end is not None}
        if not wanted:
            return
        found = await self.items.named(wanted)
        for end in wanted:
            item = found.get(end)
            if item is None or item.deleted_at is not None or item.kind == ItemKind.CONNECTION:
                raise _unjoinable()

    async def update(self, wanted: list[ItemChange]) -> None:
        found = await self._current(wanted)
        for change in wanted:
            item, values = found[change.id], change.values()
            if "text" in values:
                words = fitting(ItemKind(item.kind), str(values["text"]))
                if words is None:
                    raise ValidationFailed(WORDS_REFUSED)
                values["text"] = words
            if values.get("slide") and item.kind != ItemKind.FRAME:
                raise ValidationFailed(ONLY_FRAMES)
            await self._led(item, change)
            different = {k: v for k, v in values.items() if getattr(item, k) != v}
            for name, value in different.items():
                setattr(item, name, value)
            if different:
                self._touch(item)

    async def _led(self, item: BoardItem, change: ItemChange) -> None:
        """A connection led elsewhere joins two items as a new one does."""
        if change.source_id is None and change.target_id is None:
            return
        ends = (change.source_id or item.source_id, change.target_id or item.target_id)
        if item.kind != ItemKind.CONNECTION or ends[0] == ends[1]:
            raise _unjoinable()
        await self._joinable([ends])

    async def delete(self, wanted: list[ItemRef]) -> None:
        """With an item go the connections at it; the answer names them all, so that the
        way back can too. One already deleted is left as it is."""
        found = await self._current(wanted, gone_is_fine=True)
        named = [found[ref.id] for ref in wanted if found[ref.id].deleted_at is None]
        if not named:
            return
        with_it = await self.items.connections_of([item.id for item in named])
        now = self.clock.now()
        for item in {i.id: i for i in (*with_it, *named)}.values():
            item.deleted_at = now
            self._touch(item)

    async def _current(
        self, wanted: Collection[ItemRef], *, gone_is_fine: bool = False
    ) -> dict[uuid.UUID, BoardItem]:
        if not wanted:
            return {}
        await self.session.flush()
        found = await self.items.named([ref.id for ref in wanted])
        stale = []
        for ref in wanted:
            item = found.get(ref.id)
            if item is None or (item.deleted_at is not None and not gone_is_fine):
                stale.append(ref.id)
            elif item.deleted_at is None and item.version != ref.version:
                stale.append(ref.id)
        if stale:
            raise _conflict(stale)
        return found

    async def _room_for(self, kinds: list[ItemKind]) -> None:
        tally = await self.items.tally()
        images = kinds.count(ItemKind.IMAGE)
        if images and tally.images + images > MAX_IMAGES:
            raise Conflict(code="board.images_full", details={"images": MAX_IMAGES})
        connections = kinds.count(ItemKind.CONNECTION)
        if (
            tally.elements + len(kinds) - connections > MAX_ELEMENTS
            or tally.connections + connections > MAX_CONNECTIONS
        ):
            raise Conflict(
                code="board.full",
                details={"elements": MAX_ELEMENTS, "connections": MAX_CONNECTIONS},
            )


def _end(end: uuid.UUID | None) -> uuid.UUID:
    assert end is not None  # every connection has both (a check of the table)
    return end


def _unjoinable() -> ValidationFailed:
    return ValidationFailed(
        "A connection joins two items of the board", code="board.connection_invalid"
    )


def _conflict(ids: list[uuid.UUID]) -> Conflict:
    return Conflict(code="board.item_conflict", details={"ids": [str(i) for i in ids]})
