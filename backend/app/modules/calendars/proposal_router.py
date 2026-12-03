"""My event proposals (plan M10 task 19): the open ones an agent's run made for me, and
my decision on each (`proposals.py`). Only mine: anyone else's id is 404
`event_proposal.not_found`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AwareDatetime

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars.event_schemas import EventOut
from app.modules.calendars.proposal_schemas import ProposalDecisionIn, ProposalOut
from app.modules.calendars.proposals import ProposalService
from app.modules.calendars.sight import Sight

proposals = APIRouter(prefix="/calendar/proposals", tags=["calendar proposals"])


@proposals.get("", response_model=Page[ProposalOut])
async def list_proposals(
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
    start: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    end: Annotated[AwareDatetime | None, Query(alias="to")] = None,
) -> Page[ProposalOut]:
    """My open proposals (oldest first); with `from`/`to` those whose event reaches
    into that range."""
    page = await ProposalService(session).page(actor, params, start=start, end=end)
    return Page[ProposalOut](
        items=[ProposalOut.of(p) for p in page.items], next_cursor=page.next_cursor
    )


@proposals.get("/{proposal_id}", response_model=ProposalOut)
async def get_proposal(proposal_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> ProposalOut:
    return ProposalOut.of(await ProposalService(session).get(actor, proposal_id))


@proposals.post("/{proposal_id}/accept", response_model=EventOut)
async def accept_proposal(
    proposal_id: uuid.UUID, body: ProposalDecisionIn, actor: ActorDep, session: SessionDep
) -> EventOut:
    """The event is made as mine, with my rights now and the AI mark."""
    event = await ProposalService(session).accept(actor, proposal_id, version=body.version)
    return EventOut.of(event, Sight.FULL)


@proposals.post("/{proposal_id}/reject", response_model=ProposalOut)
async def reject_proposal(
    proposal_id: uuid.UUID, body: ProposalDecisionIn, actor: ActorDep, session: SessionDep
) -> ProposalOut:
    return ProposalOut.of(
        await ProposalService(session).reject(actor, proposal_id, version=body.version)
    )
