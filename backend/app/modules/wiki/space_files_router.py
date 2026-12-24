import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.wiki.attachment_schemas import AttachmentOut
from app.modules.wiki.space_files import SpaceFiles

space_files = APIRouter(prefix="/spaces/{space_id}/files", tags=["wiki"])


class SpaceFilesQuery(PageParams):
    """`q`: part of a file's name; empty lists them all."""

    q: str = Field(default="", max_length=100)


class SpaceFileOut(AttachmentOut):
    """A file with the title of the page it hangs on (`page_id`). `conversion` is not
    told here (always null): the page's own list and the preview do."""

    page_title: str


class FilesPageOut(BaseModel):
    """The page a file goes to when no other is chosen; upload to
    `/api/pages/{page_id}/attachments`."""

    page_id: uuid.UUID
    title: str


@space_files.get("", response_model=Page[SpaceFileOut])
async def list_space_files(
    space_id: uuid.UUID,
    query: Annotated[SpaceFilesQuery, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Page[SpaceFileOut]:
    """The files on the space's pages the caller sees, newest first."""
    page = await SpaceFiles(session).list(actor, space_id, query.q, query)
    return Page[SpaceFileOut](
        items=[
            SpaceFileOut(**AttachmentOut.of(f.attachment).model_dump(), page_title=f.page_title)
            for f in page.items
        ],
        next_cursor=page.next_cursor,
    )


@space_files.post("/page", response_model=FilesPageOut)
async def files_page(space_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> FilesPageOut:
    """The space's page for loose files (`page.create`), made if there is none yet."""
    page = await SpaceFiles(session).page(actor, space_id)
    return FilesPageOut(page_id=page.id, title=page.title)
