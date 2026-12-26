import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.auth.write_limits import COUNTED
from app.modules.spaces.schemas import (
    MemberType,
    SpaceCreate,
    SpaceMemberIn,
    SpaceMemberOut,
    SpaceOut,
    SpaceUpdateIn,
)
from app.modules.spaces.service import SpaceService
from app.modules.spaces.view import space_out, spaces_out

router = APIRouter(prefix="/spaces", tags=["spaces"])


@router.get("", response_model=Page[SpaceOut])
async def list_spaces(
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
    include_others_personal: Annotated[
        bool, Query(description="false: leave out other people's personal spaces")
    ] = True,
    team_id: Annotated[uuid.UUID | None, Query(description="only this team's spaces")] = None,
) -> Page[SpaceOut]:
    page = await SpaceService(session).list_visible(
        actor, params, include_others_personal=include_others_personal, team_id=team_id
    )
    items = await spaces_out(session, actor, page.items)
    return Page[SpaceOut](items=items, next_cursor=page.next_cursor)


@router.post("", response_model=SpaceOut, status_code=201, dependencies=COUNTED)
async def create_space(body: SpaceCreate, actor: ActorDep, session: SessionDep) -> SpaceOut:
    space = await SpaceService(session).create(
        actor,
        body.kind,
        body.name,
        description=body.description,
        icon=body.icon,
        ai_policy=body.ai_policy,
        allowed_locations=body.allowed_locations,
        team_id=body.team_id,
    )
    return await space_out(session, actor, space)


@router.get("/{space_id}", response_model=SpaceOut)
async def get_space(space_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> SpaceOut:
    space = await SpaceService(session).get(actor, space_id)
    return await space_out(session, actor, space)


@router.patch("/{space_id}", response_model=SpaceOut)
async def update_space(
    space_id: uuid.UUID, body: SpaceUpdateIn, actor: ActorDep, session: SessionDep
) -> SpaceOut:
    space = await SpaceService(session).update(actor, space_id, body, body.version)
    return await space_out(session, actor, space)


@router.get("/{space_id}/members", response_model=Page[SpaceMemberOut])
async def list_space_members(
    space_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[SpaceMemberOut]:
    page = await SpaceService(session).members(actor, space_id, params)
    return Page[SpaceMemberOut](
        items=[SpaceMemberOut.of(row) for row in page.items],
        next_cursor=page.next_cursor,
    )


@router.put("/{space_id}/members", response_model=SpaceMemberOut)
async def set_space_member(
    space_id: uuid.UUID, body: SpaceMemberIn, actor: ActorDep, session: SessionDep
) -> SpaceMemberOut:
    member = await SpaceService(session).set_member(
        actor, space_id, body.member_type, body.member_id, body.role
    )
    return SpaceMemberOut.of(member)


@router.delete("/{space_id}/members/{member_type}/{member_id}", status_code=204)
async def remove_space_member(
    space_id: uuid.UUID,
    member_type: MemberType,
    member_id: uuid.UUID,
    actor: ActorDep,
    session: SessionDep,
) -> None:
    await SpaceService(session).remove_member(actor, space_id, member_type, member_id)
