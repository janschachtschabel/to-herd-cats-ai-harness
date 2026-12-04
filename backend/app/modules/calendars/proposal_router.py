"""My event proposals (plan M10 task 19): the open ones an agent's run made for me, and
my decision on each (`proposals.py`); by id also the ones I decided, until they go.
Only mine: anyone else's id is 404 `event_proposal.not_found`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AwareDatetime

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars.event_schemas import EventOut
from app.modules.calendars.proposal_schemas import EventProposalDecisionIn, EventProposalOut
from app.modules.calendars.proposals import ProposalService
from app.modules.calendars.sight import Sight

proposals = APIRouter(prefix="/calendar/proposals", tags=["calendar proposals"])


@proposals.get("", response_model=Page[EventProposalOut])
async def list_proposals(
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
    start: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    end: Annotated[AwareDatetime | None, Query(alias="to")] = None,
) -> Page[EventProposalOut]:
    """My open proposals (oldest first); with `from`/`to` those whose event reaches
    into that range."""
    service = ProposalService(session)
    page = await service.page(actor, params, start=start, end=end)
    names = await service.names(actor, page.items)
    return Page[EventProposalOut](
        items=[EventProposalOut.of(p, names) for p in page.items], next_cursor=page.next_cursor
    )


@proposals.get("/{proposal_id}", response_model=EventProposalOut)
async def get_proposal(
    proposal_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> EventProposalOut:
    """My proposal: an open one not expired, or one I decided (its `state` and, once
    accepted, the `event_id` it made) until it goes."""
    service = ProposalService(session)
    proposal = await service.get(actor, proposal_id)
    return EventProposalOut.of(proposal, await service.names(actor, [proposal]))


@proposals.post("/{proposal_id}/accept", response_model=EventOut)
async def accept_proposal(
    proposal_id: uuid.UUID, body: EventProposalDecisionIn, actor: ActorDep, session: SessionDep
) -> EventOut:
    """The event is made as mine, with my rights now and the AI mark."""
    event = await ProposalService(session).accept(actor, proposal_id, version=body.version)
    return EventOut.of(event, Sight.FULL)


@proposals.post("/{proposal_id}/reject", response_model=EventProposalOut)
async def reject_proposal(
    proposal_id: uuid.UUID, body: EventProposalDecisionIn, actor: ActorDep, session: SessionDep
) -> EventProposalOut:
    service = ProposalService(session)
    proposal = await service.reject(actor, proposal_id, version=body.version)
    return EventProposalOut.of(proposal, await service.names(actor, [proposal]))
