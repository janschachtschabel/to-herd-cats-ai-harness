"""The vault API of the Obsidian plugin: no session, the connection's key as a bearer
(`auth.py`), one space. Every change names the `version` it was made at and answers the
entry as it is then; 409 `page.version_conflict`, `attachment.version_conflict`,
`vault.path_taken` or `vault.path_changed` when somebody was faster."""

import uuid
from typing import Annotated, Literal, Self

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.config import get_settings
from app.core.pagination import PageParams
from app.modules.auth.deps import SessionDep
from app.modules.obsidian.auth import resolve
from app.modules.obsidian.vault import ConnectedVault
from app.modules.wiki.attachments_router import UPLOAD_BODY, download_headers

router = APIRouter(prefix="/obsidian/vault", tags=["obsidian"])

MAX_PATH_CHARS = 1_000
NO_STORE = {"Cache-Control": "no-store"}
Path = Annotated[str, Field(min_length=1, max_length=MAX_PATH_CHARS)]


async def _vault(request: Request, session: SessionDep) -> ConnectedVault:
    address = request.client.host if request.client else None
    return ConnectedVault(
        session, await resolve(session, request.headers.get("authorization"), address)
    )


VaultDep = Annotated[ConnectedVault, Depends(_vault)]


class VaultSpaceOut(BaseModel):
    id: uuid.UUID
    name: str


class VaultOut(BaseModel):
    """`state` changes with anything in the vault. Without `can_write` the plugin only
    fetches. `max_file_bytes`: larger files are refused. `restored` names the last backup
    put back, if any: after another one versions may repeat, nothing read before counts."""

    space: VaultSpaceOut
    can_write: bool
    state: str
    restored: uuid.UUID | None
    max_file_bytes: int


class VaultEntryOut(BaseModel):
    """`sha256`: a file's, and a note's text as `GET /notes/{id}` gives it (null in the
    list: a note's `version` may rise with the same text). `size`: a file's."""

    model_config = ConfigDict(from_attributes=True)

    kind: Literal["note", "file"]
    id: uuid.UUID
    path: str
    version: int
    size: int | None
    sha256: str | None


class VaultEntriesOut(BaseModel):
    items: list[VaultEntryOut]
    next_cursor: str | None
    state: str


class VaultNoteOut(BaseModel):
    entry: VaultEntryOut
    text: str


class _Versioned(BaseModel):
    """Nothing: a new one. `id` and `version`: the one that is there, as it was read."""

    id: uuid.UUID | None = None
    version: int | None = None

    @model_validator(mode="after")
    def _both(self) -> Self:
        if (self.id is None) != (self.version is None):
            raise ValueError("id and version go together")
        return self


class VaultNoteIn(_Versioned):
    """A new note, or other text for one."""

    model_config = ConfigDict(extra="forbid")

    path: Path
    text: str


class VaultFileIn(_Versioned):
    """The same for a file; its bytes are the body."""

    path: Path


class VaultMoveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: Path
    version: int


class VaultCompareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    version: int


class VaultSameOut(BaseModel):
    same: bool


@router.get("", response_model=VaultOut)
async def read_vault(vault: VaultDep) -> VaultOut:
    """Which space this key opens, whether it may write, and the vault's state."""
    return VaultOut(
        space=VaultSpaceOut(id=vault.space.id, name=vault.space.name),
        can_write=await vault.can_write(),
        state=await vault.state(),
        restored=await vault.restored(),
        max_file_bytes=get_settings().attachment_max_bytes,
    )


@router.get("/entries", response_model=VaultEntriesOut)
async def list_vault_entries(
    params: Annotated[PageParams, Query()], vault: VaultDep
) -> VaultEntriesOut:
    """Every note and file, by path. Another `state` than the page before: begin again."""
    found = await vault.entries(params)
    return VaultEntriesOut(
        items=[VaultEntryOut.model_validate(e) for e in found.page.items],
        next_cursor=found.page.next_cursor,
        state=found.state,
    )


@router.put("/notes", response_model=VaultEntryOut)
async def write_vault_note(body: VaultNoteIn, vault: VaultDep) -> VaultEntryOut:
    """A note at its path; the folders above it become pages."""
    written = await vault.writer.put_note(body.path, body.text, body.id, body.version)
    entry, _ = await vault.note(written.id)
    return VaultEntryOut.model_validate(entry)


@router.get("/notes/{page_id}", response_model=VaultNoteOut)
async def read_vault_note(page_id: uuid.UUID, vault: VaultDep, response: Response) -> VaultNoteOut:
    """The note as Markdown with its properties, links as the vault writes them."""
    response.headers.update(NO_STORE)
    entry, text = await vault.note(page_id)
    return VaultNoteOut(entry=VaultEntryOut.model_validate(entry), text=text)


@router.post("/notes/{page_id}/compare", response_model=VaultSameOut)
async def compare_vault_note(
    page_id: uuid.UUID, body: VaultCompareIn, vault: VaultDep
) -> VaultSameOut:
    """Whether the text differs from the note's only in how the app writes it. Changes
    nothing: for a note both sides have that never met."""
    return VaultSameOut(same=await vault.same(page_id, body.text, body.version))


@router.post("/notes/{page_id}/move", response_model=VaultEntryOut)
async def move_vault_note(page_id: uuid.UUID, body: VaultMoveIn, vault: VaultDep) -> VaultEntryOut:
    """The note alone goes to another path; notes in its folder stay."""
    await vault.writer.move_note(page_id, body.path, body.version)
    entry, _ = await vault.note(page_id)
    return VaultEntryOut.model_validate(entry)


@router.delete("/notes/{page_id}", status_code=204)
async def delete_vault_note(page_id: uuid.UUID, version: int, vault: VaultDep) -> Response:
    """Into the app's trash."""
    await vault.writer.delete_note(page_id, version)
    return Response(status_code=204)


@router.put("/files", response_model=VaultEntryOut, openapi_extra=UPLOAD_BODY)
async def write_vault_file(
    params: Annotated[VaultFileIn, Query()], request: Request, vault: VaultDep
) -> VaultEntryOut:
    """A file at its path, the raw bytes as the body (type by content, virus scan and
    size limit as for every attachment)."""
    entry = await vault.writer.put_file(params.path, request.stream(), params.id, params.version)
    return VaultEntryOut.model_validate(entry)


@router.get("/files/{file_id}", response_class=StreamingResponse)
async def read_vault_file(file_id: uuid.UUID, vault: VaultDep) -> StreamingResponse:
    attachment, chunks = await vault.file(file_id)
    headers = download_headers(attachment, inline=False) | NO_STORE
    return StreamingResponse(chunks, media_type="application/octet-stream", headers=headers)


@router.post("/files/{file_id}/move", response_model=VaultEntryOut)
async def move_vault_file(file_id: uuid.UUID, body: VaultMoveIn, vault: VaultDep) -> VaultEntryOut:
    entry = await vault.writer.move_file(file_id, body.path, body.version)
    return VaultEntryOut.model_validate(entry)


@router.delete("/files/{file_id}", status_code=204)
async def delete_vault_file(file_id: uuid.UUID, version: int, vault: VaultDep) -> Response:
    """For good, as everywhere in the app: attachments have no trash."""
    await vault.writer.delete_file(file_id, version)
    return Response(status_code=204)
