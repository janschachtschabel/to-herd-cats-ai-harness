"""Ordering a column by hand (spec 2027-01-01-ticket-neben-dem-board).

- Placing needs `ticket.edit` and the version read, like any change, but is none of the
  ticket: no version, timeline entry, notification or trigger. Coming from another column,
  the status changes too, through `TicketService.update`, in the same transaction.
- A card is laid before or after another of the column as it is now; if that one is not
  there (any more), 409 `ticket.place_gone` and nothing changes.
- Beside a placed card it takes the middle of the gap. Beside one without a place, or where
  the gap has run out, the whole column is counted anew in the order it shows.
- Everything that writes places holds the space's status lock, before any ticket (the order
  of `claiming.py`), so two people ordering one column take turns.
- Who looks at the board hears of it (`ticket.ordered`, the space's id alone).
"""

import uuid
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import Conflict
from app.modules.tickets.base import editable, ticket_repository
from app.modules.tickets.events import ordered_event
from app.modules.tickets.place_repository import PlaceRepository
from app.modules.tickets.repository import TicketView
from app.modules.tickets.service import TicketService
from app.modules.tickets.statuses import status_not_found, status_repository


class Side(StrEnum):
    BEFORE = "before"
    AFTER = "after"


class TicketPlaces:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _repo(self, actor: Actor) -> PlaceRepository:
        return PlaceRepository(self.session, ticket_repository(self.session, actor).scope)

    async def place(
        self,
        actor: Actor,
        number: int,
        version: int,
        status_id: uuid.UUID,
        next_to: uuid.UUID,
        side: Side,
    ) -> TicketView:
        found = await ticket_repository(self.session, actor).by_number(number)
        if found is not None:  # else `editable` answers
            await status_repository(self.session, actor).lock_space(found.space_id)
        _, ticket = await editable(self.session, actor, number, version)
        space_id, repo = ticket.space_id, self._repo(actor)
        status = await status_repository(self.session, actor).get(status_id)
        if status is not None and status.space_id == space_id:  # else `update` refuses it
            rank = await repo.rank_of(space_id, status_id, next_to)
            if rank is None or next_to == ticket.id:
                raise Conflict(code="ticket.place_gone")
        else:
            rank = 0.0
        view = await TicketService(self.session).update(
            actor, number, version, {"status_id": status_id}
        )
        between = await self._between(repo, space_id, status_id, rank, ticket.id, side)
        if between is not None:
            await repo.put([ticket.id], between)
        else:
            ids = await repo.ids(space_id, status_id, ticket.id)
            if next_to not in ids:  # a change of status takes no lock of the space
                raise Conflict(code="ticket.place_gone")
            ids.insert(ids.index(next_to) + (side == Side.AFTER), ticket.id)
            await repo.put(ids)
        await ordered_event(self.session, actor, space_id, status_id)
        return view

    async def _between(
        self,
        repo: PlaceRepository,
        space_id: uuid.UUID,
        status_id: uuid.UUID,
        rank: float,
        ticket_id: uuid.UUID,
        side: Side,
    ) -> float | None:
        """The middle between the card at `rank` and the one on that side of it; None
        where the column has to be counted anew."""
        if rank == 0:
            return None
        above = side == Side.BEFORE
        other = await repo.neighbour(space_id, status_id, rank, ticket_id, above=above)
        if other is None:
            other = 0.0 if above else rank + 2
        middle = (rank + other) / 2
        return middle if min(rank, other) < middle < max(rank, other) else None

    async def reset(self, actor: Actor, space_id: uuid.UUID, status_id: uuid.UUID) -> None:
        """Back to the fixed order, for everyone."""
        await require(self.session, actor, Action.TICKET_EDIT, space_id)
        statuses = status_repository(self.session, actor)
        await statuses.lock_space(space_id)
        status = await statuses.get(status_id)
        if status is None or status.space_id != space_id:
            raise status_not_found()
        if await self._repo(actor).forget(space_id, status_id):
            await ordered_event(self.session, actor, space_id, status_id)
