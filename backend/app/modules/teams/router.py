from typing import Annotated

from fastapi import APIRouter, Query

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.auth.write_limits import COUNTED
from app.modules.groups.schemas import GroupOut
from app.modules.spaces.view import space_out
from app.modules.teams.schemas import TeamCreate, TeamMade, TeamOut
from app.modules.teams.service import TeamService

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("", response_model=Page[TeamOut])
async def list_teams(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[TeamOut]:
    page = await TeamService(session).list(actor, params)
    return Page[TeamOut](
        items=[TeamOut.model_validate(g) for g in page.items], next_cursor=page.next_cursor
    )


@router.post("", response_model=TeamMade, status_code=201, dependencies=COUNTED)
async def create_team(body: TeamCreate, actor: ActorDep, session: SessionDep) -> TeamMade:
    """The team, its people and its space in one step (`group.manage`)."""
    team, space = await TeamService(session).create(actor, body)
    return TeamMade(
        team=GroupOut.model_validate(team),
        space=await space_out(session, actor, space) if space is not None else None,
    )
