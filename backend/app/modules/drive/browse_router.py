"""Browsing and searching Drive (plan M11 decision 7 and 9, task 5): a linked folder's
content (`GET /api/drive/links/{id}/children`), a whole account for who manages it
(`GET /api/drive/accounts/{id}/browse`) and the search over linked folders (`GET
/api/drive/search`). Each asks Google, counted with a link's details (60 per person in
10 minutes, 429 `drive.limited`), committing before it asks; `COUNTED`
(`web/public.py`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.pagination import PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.drive.browse import MAX_PATH, Browse
from app.modules.drive.link_schemas import DriveListingOut, DriveSearchOut, FileId
from app.modules.drive.search import DriveSearch

browse = APIRouter(prefix="/drive", tags=["drive"])

Params = Annotated[PageParams, Query()]
Text = Annotated[str, Query(min_length=1, max_length=200)]


@browse.get("/links/{link_id}/children", response_model=DriveListingOut)
async def drive_link_children(
    link_id: uuid.UUID,
    params: Params,
    actor: ActorDep,
    session: SessionDep,
    path: Annotated[list[FileId] | None, Query(max_length=MAX_PATH)] = None,
) -> DriveListingOut:
    """The content of the linked folder, or of the folder `path` leads to below it (at
    most five folders, each checked downward at Google)."""
    found = await Browse(session).inside(actor, link_id, path or [], params)
    return DriveListingOut.of(found)


@browse.get("/accounts/{account_id}/browse", response_model=DriveListingOut)
async def browse_drive_account(
    account_id: uuid.UUID,
    params: Params,
    actor: ActorDep,
    session: SessionDep,
    folder: FileId | None = None,
    q: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
) -> DriveListingOut:
    """The whole account (its root, `folder`, or files named like `q`): only for who
    manages the connection (her own; a space's with `drive.moderate`)."""
    found = await Browse(session).pick(actor, account_id, folder, q, params)
    return DriveListingOut.of(found)


@browse.get("/search", response_model=DriveSearchOut)
async def search_drive(
    q: Text, params: Params, actor: ActorDep, session: SessionDep
) -> DriveSearchOut:
    """Files whose text holds `q` below the linked folders she reads, live at Google."""
    return DriveSearchOut.of(await DriveSearch(session).search(actor, q, params))
