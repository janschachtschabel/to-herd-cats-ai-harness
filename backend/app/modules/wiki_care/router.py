import uuid

from fastapi import APIRouter

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.auth.write_limits import COUNTED
from app.modules.wiki_care.schemas import CareIn, CareOut
from app.modules.wiki_care.service import CareService

router = APIRouter(prefix="/spaces/{space_id}/care", tags=["wiki"])


@router.get("", response_model=CareOut)
async def get_care(space_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> CareOut:
    """Which agent keeps the space's wiki, and whether the caller may set one up."""
    return await CareService(session).get(actor, space_id)


@router.post("", response_model=CareOut, status_code=201, dependencies=COUNTED)
async def set_up_care(
    space_id: uuid.UUID, body: CareIn, actor: ActorDep, session: SessionDep
) -> CareOut:
    """The agent, its pages and its tasks in one step."""
    return await CareService(session).set_up(actor, space_id, body.mode)
