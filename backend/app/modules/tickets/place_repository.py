"""The SQL of the places in a column (`place_models.py`). Every write happens under the
space's status lock (`places.py`), so the ranks of a column never change underneath."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Double, and_, delete, exists, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, insert
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.modules.tickets.models import WorkItem
from app.modules.tickets.place_models import TicketPlace
from app.modules.tickets.view_repository import PLACE, PLACED_KEY, ViewRepository


class PlaceRepository(ViewRepository):
    def _in_column(self, space_id: uuid.UUID, status_id: uuid.UUID) -> ColumnElement[bool]:
        return and_(self._visible(), self._in_space(space_id), WorkItem.status_id == status_id)

    async def rank_of(
        self, space_id: uuid.UUID, status_id: uuid.UUID, ticket_id: uuid.UUID
    ) -> float | None:
        """The ticket's rank in the column: 0 without a place, None if it is not there."""
        stmt = select(PLACE).where(self._in_column(space_id, status_id), WorkItem.id == ticket_id)
        found = await self.session.scalar(stmt)
        return None if found is None else float(found)

    async def neighbour(
        self,
        space_id: uuid.UUID,
        status_id: uuid.UUID,
        rank: float,
        besides: uuid.UUID,
        *,
        above: bool,
    ) -> float | None:
        """The rank next to `rank` in the column, above it (0: nothing placed there) or
        below it (None: it is the last), the ticket `besides` left out."""
        edge = func.max(PLACE) if above else func.min(PLACE)
        beyond = PLACE < rank if above else PLACE > rank
        stmt = select(edge).where(
            self._in_column(space_id, status_id), beyond, WorkItem.id != besides
        )
        found = await self.session.scalar(stmt)
        return None if found is None else float(found)

    async def ids(
        self, space_id: uuid.UUID, status_id: uuid.UUID, besides: uuid.UUID
    ) -> list[uuid.UUID]:
        """The whole column in its order, the ticket `besides` left out."""
        stmt = (
            select(WorkItem.id)
            .where(self._in_column(space_id, status_id), WorkItem.id != besides)
            .order_by(*PLACED_KEY)
        )
        return list(await self.session.scalars(stmt))

    async def put(self, ticket_ids: Sequence[uuid.UUID], first: float = 1) -> None:
        """These tickets at `first`, `first` + 1 and so on, in the status they have now."""
        given = (
            func.unnest(literal(list(ticket_ids), ARRAY(PG_UUID(as_uuid=True))))
            .table_valued("id", with_ordinality="nth")
            .render_derived()
        )
        rows = (
            select(
                WorkItem.id,
                WorkItem.org_id,
                literal(first - 1, Double) + given.c.nth,
                WorkItem.status_changed_at,
            )
            .join(given, given.c.id == WorkItem.id)
            .where(WorkItem.org_id == self.scope.org_id)
        )
        stmt = insert(TicketPlace).from_select(["ticket_id", "org_id", "rank", "since"], rows)
        new = stmt.excluded
        await self.session.execute(
            stmt.on_conflict_do_update(
                index_elements=["ticket_id"], set_={"rank": new.rank, "since": new.since}
            )
        )

    async def forget(self, space_id: uuid.UUID, status_id: uuid.UUID) -> bool:
        """Every place of the column; whether there was one that counted."""
        here = exists().where(
            self._in_column(space_id, status_id), WorkItem.id == TicketPlace.ticket_id
        )
        was = bool(await self.ordered(space_id, status_id))
        await self.session.execute(
            delete(TicketPlace)
            .where(TicketPlace.org_id == self.scope.org_id, here)
            .execution_options(synchronize_session=False)
        )
        return was
