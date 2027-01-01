"""Ordering the board's columns by hand (`places.py`)."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.tickets.places import Side, TicketPlaces
from app.modules.tickets.router import full_ticket, ticket_number
from app.modules.tickets.schemas import TicketOut

ticket_places = APIRouter(prefix="/tickets/{number}", tags=["tickets"])
column_orders = APIRouter(prefix="/spaces/{space_id}/board/{status_id}", tags=["tickets"])


class TicketPlaceIn(BaseModel):
    """Where the card goes: into the column `status_id`, before or after the ticket
    `next_to` of it. `version`: the ticket's, as read."""

    model_config = ConfigDict(extra="forbid")

    status_id: uuid.UUID
    next_to: uuid.UUID = Field(description="the id of another ticket of that column")
    side: Side
    version: int


@ticket_places.post("/place", response_model=TicketOut)
async def place_ticket(
    number: int, body: TicketPlaceIn, actor: ActorDep, session: SessionDep
) -> TicketOut:
    """Lay a card beside another, for everyone who sees the board (`ticket.edit`). Within
    its column the ticket itself does not change."""
    view = await TicketPlaces(session).place(
        actor, ticket_number(number), body.version, body.status_id, body.next_to, body.side
    )
    return await full_ticket(session, actor, view)


@column_orders.delete("/order", status_code=204)
async def reset_column_order(
    space_id: uuid.UUID, status_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> None:
    """The column back to the fixed order: priority, due date, number (`ticket.edit`)."""
    await TicketPlaces(session).reset(actor, space_id, status_id)
