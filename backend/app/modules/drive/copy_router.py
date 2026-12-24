"""Copying a Drive file as an attachment (plan M5 rest task 9): `POST
/api/drive/links/{id}/attachment`. Counted with the details (60 per person in 10
minutes, 429 `drive.limited`) and, as every upload, in the upload area of the write
limit (`COUNTED`, `web/public.py`; `UPLOAD` here); it commits before it asks Google."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.auth.write_limits import UPLOAD
from app.modules.drive.copying import Copy
from app.modules.drive.link_schemas import FileId
from app.modules.wiki.attachment_schemas import AttachmentOut
from app.modules.wiki.attachments import AttachmentService

copies = APIRouter(prefix="/drive/links", tags=["drive"])


class DriveCopyIn(BaseModel):
    """`page_id`: the page that gets the file (`page.edit` on it); `file_id`: a file
    below the linked folder (else the linked file itself)."""

    model_config = ConfigDict(extra="forbid")

    page_id: uuid.UUID
    file_id: FileId | None = None


@copies.post(
    "/{link_id}/attachment", response_model=AttachmentOut, status_code=201, dependencies=UPLOAD
)
async def copy_drive_file(
    link_id: uuid.UUID, body: DriveCopyIn, actor: ActorDep, session: SessionDep
) -> AttachmentOut:
    """The file as Google holds it now becomes an attachment of the page: a copy (later
    changes do not follow), at most `HERD_ATTACHMENT_MAX_BYTES`, its type decided by the
    content (415), locked for AI when the file is locked anywhere. Google's own
    documents have no bytes: 422 `drive.copy_unavailable`."""
    made = await Copy(session).as_attachment(
        actor, link_id, page_id=body.page_id, file_id=body.file_id
    )
    states = await AttachmentService(session).conversions([made])
    return AttachmentOut.of(made, states.get(made.id))
