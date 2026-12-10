"""Taking a Drive file over as a page (plan M11 task 6): `POST
/api/drive/links/{id}/page`. Counted with the details (60 per person in 10 minutes,
429 `drive.limited`) and against the write limit (`COUNTED`, `web/public.py`); it
commits before it asks Google."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_schemas import DriveLinkOut, FileId
from app.modules.drive.links import Listed
from app.modules.drive.taking_over import TakeOver
from app.modules.wiki.present import page_out
from app.modules.wiki.schemas import PageOut

takeover = APIRouter(prefix="/drive/links", tags=["drive"])


class DriveTakeOverIn(BaseModel):
    """`space_id`: where the page is made (`page.create` there), below `parent_id`;
    `file_id`: a file below the linked folder (else the linked file itself)."""

    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID
    parent_id: uuid.UUID | None = None
    file_id: FileId | None = None


class DriveTakeOverOut(BaseModel):
    """`page`: the new draft; `link`: its link to the source; `truncated`: the page
    holds less than the file (a sheet beyond 500 rows, text beyond a page's length)."""

    page: PageOut
    link: DriveLinkOut
    truncated: bool


@takeover.post("/{link_id}/page", response_model=DriveTakeOverOut, status_code=201)
async def take_drive_file_over(
    link_id: uuid.UUID, body: DriveTakeOverIn, actor: ActorDep, session: SessionDep
) -> DriveTakeOverOut:
    made = await TakeOver(session).as_page(
        actor, link_id, space_id=body.space_id, parent_id=body.parent_id, file_id=body.file_id
    )
    elsewhere = await LinkRepository(session, actor.org_id).locked_elsewhere(made.link.id)
    return DriveTakeOverOut(
        page=await page_out(session, actor, made.page),
        link=DriveLinkOut.of(Listed(made.link, elsewhere)),
        truncated=made.truncated,
    )
