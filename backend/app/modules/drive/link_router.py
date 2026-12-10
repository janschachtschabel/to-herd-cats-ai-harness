"""Drive links (plan M11 task 4): a target's links (`/api/pages/{id}/drive-links`,
`/api/tickets/{number}/drive-links`, `/api/spaces/{id}/drive-links`) and one link by
id (`/api/drive/links/{id}`: details, the lock for AI, detaching, the title's refresh).
Every route `COUNTED` (`web/public.py`); the routes that ask Google commit before they
ask (`between`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.drive.details import LinkDetails
from app.modules.drive.link_models import Target, TargetKind
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_schemas import (
    DriveLinkDetailsOut,
    DriveLinkIn,
    DriveLinkLockIn,
    DriveLinkOut,
    DriveLinkVersionIn,
)
from app.modules.drive.links import LinkService, Listed

page_links = APIRouter(prefix="/pages/{page_id}/drive-links", tags=["drive"])
ticket_links = APIRouter(prefix="/tickets/{number}/drive-links", tags=["drive"])
space_links = APIRouter(prefix="/spaces/{space_id}/drive-links", tags=["drive"])
links = APIRouter(prefix="/drive/links", tags=["drive"])

Params = Annotated[PageParams, Query()]


async def _list(
    session: SessionDep, actor: ActorDep, target: Target, params: PageParams
) -> Page[DriveLinkOut]:
    page = await LinkService(session).list_for(actor, target, params)
    return Page[DriveLinkOut](
        items=[DriveLinkOut.of(i) for i in page.items], next_cursor=page.next_cursor
    )


async def _attach(
    session: SessionDep, actor: ActorDep, target: Target, body: DriveLinkIn
) -> DriveLinkOut:
    made = await LinkService(session).attach(
        actor, target, body.account_id, body.file_id, no_ai=body.no_ai
    )
    elsewhere = await LinkRepository(session, actor.org_id).locked_elsewhere(made.id)
    return DriveLinkOut.of(Listed(made, elsewhere))


@page_links.get("", response_model=Page[DriveLinkOut])
async def list_page_drive_links(
    page_id: uuid.UUID, params: Params, actor: ActorDep, session: SessionDep
) -> Page[DriveLinkOut]:
    return await _list(session, actor, Target(TargetKind.PAGE, page_id), params)


@page_links.post("", response_model=DriveLinkOut, status_code=201)
async def attach_to_page(
    page_id: uuid.UUID, body: DriveLinkIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    return await _attach(session, actor, Target(TargetKind.PAGE, page_id), body)


@ticket_links.get("", response_model=Page[DriveLinkOut])
async def list_ticket_drive_links(
    number: int, params: Params, actor: ActorDep, session: SessionDep
) -> Page[DriveLinkOut]:
    return await _list(session, actor, Target(TargetKind.TICKET, number), params)


@ticket_links.post("", response_model=DriveLinkOut, status_code=201)
async def attach_to_ticket(
    number: int, body: DriveLinkIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    return await _attach(session, actor, Target(TargetKind.TICKET, number), body)


@space_links.get("", response_model=Page[DriveLinkOut])
async def list_space_drive_links(
    space_id: uuid.UUID, params: Params, actor: ActorDep, session: SessionDep
) -> Page[DriveLinkOut]:
    return await _list(session, actor, Target(TargetKind.SPACE, space_id), params)


@space_links.post("", response_model=DriveLinkOut, status_code=201)
async def attach_to_space(
    space_id: uuid.UUID, body: DriveLinkIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    """The space itself: `drive.moderate` there."""
    return await _attach(session, actor, Target(TargetKind.SPACE, space_id), body)


@links.get("/{link_id}", response_model=DriveLinkDetailsOut)
async def drive_link_details(
    link_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> DriveLinkDetailsOut:
    """Asks Google (counted: 60 per person in 10 minutes); never changes the link."""
    return DriveLinkDetailsOut.of(await LinkDetails(session).details(actor, link_id))


@links.patch("/{link_id}", response_model=DriveLinkOut)
async def lock_drive_link(
    link_id: uuid.UUID, body: DriveLinkLockIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    """The lock for AI (`drive.moderate` in the link's space)."""
    listed = await LinkService(session).lock(actor, link_id, body.no_ai, body.version)
    return DriveLinkOut.of(listed)


@links.delete("/{link_id}", status_code=204)
async def detach_drive_link(link_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> Response:
    await LinkService(session).detach(actor, link_id)
    return Response(status_code=204)


@links.post("/{link_id}/title", response_model=DriveLinkOut)
async def refresh_drive_link_title(
    link_id: uuid.UUID, body: DriveLinkVersionIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    """The title as Google names the file now (the target's edit right, a connection
    that opens it)."""
    listed = await LinkDetails(session).refresh_title(actor, link_id, body.version)
    return DriveLinkOut.of(listed)


@links.post("/{link_id}/walk", response_model=DriveLinkOut)
async def walk_drive_link(
    link_id: uuid.UUID, body: DriveLinkVersionIn, actor: ActorDep, session: SessionDep
) -> DriveLinkOut:
    """ "Ordner neu einlesen": a linked folder walked anew (counted like the details; the
    target's edit right, a connection that opens it)."""
    return DriveLinkOut.of(await LinkDetails(session).rewalk(actor, link_id, body.version))
