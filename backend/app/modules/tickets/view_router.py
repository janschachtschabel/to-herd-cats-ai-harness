import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.actor import Actor
from app.core.errors import ValidationFailed
from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.tickets.daily import MAX_CELL, DailyBoard
from app.modules.tickets.listing import Filters
from app.modules.tickets.models import TicketKind
from app.modules.tickets.router import (
    AssigneeQuery,
    SprintQuery,
    TagQuery,
    TextQuery,
    assignee_filter,
    sprint_filter,
)
from app.modules.tickets.schemas import TicketSummaryOut
from app.modules.tickets.view_schemas import BoardColumnOut, BoardOut, EpicOut, TicketCountsOut
from app.modules.tickets.views import TicketViews

space_views = APIRouter(prefix="/spaces/{space_id}", tags=["tickets"])
ticket_counts = APIRouter(prefix="/tickets", tags=["tickets"])  # before /tickets/{number}

EpicQuery = Annotated[
    uuid.UUID | None, Query(description="only an epic's children and their children")
]


def _filters(
    actor: Actor,
    assignee: str | None,
    kind: TicketKind | None,
    tag: list[uuid.UUID] | None,
    epic: uuid.UUID | None,
    sprint: str | None,
    q: str | None,
) -> Filters:
    return Filters(
        kind=kind,
        tag_ids=tuple(dict.fromkeys(tag or ())),
        epic_id=epic,
        q=q,
        **assignee_filter(assignee, actor),
        **sprint_filter(sprint),
    )


@space_views.get("/board", response_model=BoardOut)
async def board(
    space_id: uuid.UUID,
    actor: ActorDep,
    session: SessionDep,
    limit: Annotated[
        int | None,
        Query(ge=1, le=100, description="tickets per column (50) or per cell (20, at most 20)"),
    ] = None,
    assignee: AssigneeQuery = None,
    kind: TicketKind | None = None,
    tag: TagQuery = None,
    epic: EpicQuery = None,
    sprint: SprintQuery = None,
    q: TextQuery = None,
    group_by: Annotated[
        Literal["assignee"] | None, Query(description="`assignee`: a row per person")
    ] = None,
) -> BoardOut:
    """The space's statuses in order, each with its count and first tickets; with
    `group_by=assignee` (the daily view) a row per person instead, `limit` tickets per
    cell (20 unless asked, at most 20, else 422)."""
    filters = _filters(actor, assignee, kind, tag, epic, sprint, q)
    if group_by == "assignee":
        if limit is not None and limit > MAX_CELL:
            raise ValidationFailed(f"At most {MAX_CELL} tickets per cell", code="validation_failed")
        daily = await DailyBoard(session).board(actor, space_id, filters, limit or MAX_CELL)
        return BoardOut.of_daily(daily)
    columns = await TicketViews(session).board(actor, space_id, filters, limit or 50)
    return BoardOut(columns=[BoardColumnOut.of(c) for c in columns])


@space_views.get("/board/{status_id}", response_model=Page[TicketSummaryOut])
async def board_column(
    space_id: uuid.UUID,
    status_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
    assignee: AssigneeQuery = None,
    kind: TicketKind | None = None,
    tag: TagQuery = None,
    epic: EpicQuery = None,
    sprint: SprintQuery = None,
    q: TextQuery = None,
) -> Page[TicketSummaryOut]:
    """More of one column, in board order (the column's `next_cursor`)."""
    filters = _filters(actor, assignee, kind, tag, epic, sprint, q)
    page = await TicketViews(session).column(actor, space_id, status_id, filters, params)
    return Page[TicketSummaryOut](
        items=[TicketSummaryOut.of(v) for v in page.items], next_cursor=page.next_cursor
    )


@space_views.get("/epics", response_model=Page[EpicOut])
async def epics(
    space_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[EpicOut]:
    """The space's epics, newest first, with their progress; an epic's children come
    from the list (`parent`)."""
    page = await TicketViews(session).epics(actor, space_id, params)
    return Page[EpicOut](
        items=[EpicOut.from_epic(e) for e in page.items], next_cursor=page.next_cursor
    )


@ticket_counts.get("/counts", response_model=TicketCountsOut)
async def counts(actor: ActorDep, session: SessionDep) -> TicketCountsOut:
    return TicketCountsOut(assigned_open=await TicketViews(session).assigned_open(actor))
