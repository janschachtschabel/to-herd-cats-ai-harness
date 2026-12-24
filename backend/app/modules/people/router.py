import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page
from app.core.security_headers import API_POLICY
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.people.schemas import PeopleQuery, PersonProfileOut, TeamPersonOut
from app.modules.people.service import PeopleService

router = APIRouter(prefix="/people", tags=["people"])

JPEG = "image/jpeg"


@router.get("", response_model=Page[TeamPersonOut])
async def list_people(
    query: Annotated[PeopleQuery, Query()], actor: ActorDep, session: SessionDep
) -> Page[TeamPersonOut]:
    """The active people of the organisation by name, as they present themselves."""
    page = await PeopleService(session).search(actor, query)
    return Page[TeamPersonOut](
        items=[TeamPersonOut.of(user) for user in page.items], next_cursor=page.next_cursor
    )


@router.get("/{person_id}", response_model=PersonProfileOut)
async def read_person(
    person_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> PersonProfileOut:
    return PersonProfileOut.of(await PeopleService(session).get(actor, person_id))


@router.get(
    "/{person_id}/photo",
    response_class=Response,
    responses={200: {"content": {JPEG: {}}}},
)
async def read_photo(
    person_id: uuid.UUID,
    actor: ActorDep,
    session: SessionDep,
    tag: Annotated[str, Query(max_length=64, description="the `photo_tag` read")] = "",
) -> Response:
    """The person's picture. Named with its own tag, the browser may keep it for a day."""
    data, current = await PeopleService(session).photo(actor, person_id)
    cache = "private, max-age=86400" if tag == current else "private, no-cache"
    return Response(
        data,
        media_type=JPEG,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": f"{API_POLICY}; sandbox",
            "Cache-Control": cache,
        },
    )
