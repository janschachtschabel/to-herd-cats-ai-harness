"""One's own connected vaults (session routes)."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.obsidian.connections import ConnectionService, Listed
from app.modules.obsidian.models import MAX_NAME_CHARS

router = APIRouter(prefix="/obsidian/connections", tags=["obsidian"])

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_NAME_CHARS)
]


class ObsidianConnectionOut(BaseModel):
    """`last_used_at`: the minute of the last call with the key."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    space_id: uuid.UUID
    space_name: str
    name: str
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None


class ObsidianConnectionCreatedOut(ObsidianConnectionOut):
    """`secret`: the key for the plugin's settings, shown this once and stored nowhere."""

    secret: str


class ObsidianConnectionIn(BaseModel):
    """`name`: what tells the device or vault apart in one's list. `second_factor_code`:
    the current TOTP code, needed when one has TOTP on."""

    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID
    name: Name
    second_factor_code: Annotated[str, Field(max_length=32)] | None = None


@router.get("", response_model=Page[ObsidianConnectionOut])
async def list_my_obsidian_connections(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ObsidianConnectionOut]:
    """My connected vaults, newest first (ended ones too, for a month)."""
    page = await ConnectionService(session).list(actor, params)
    return Page[ObsidianConnectionOut](
        items=[ObsidianConnectionOut(**_out(row)) for row in page.items],
        next_cursor=page.next_cursor,
    )


@router.post("", response_model=ObsidianConnectionCreatedOut, status_code=201)
async def connect_obsidian(
    body: ObsidianConnectionIn, actor: ActorDep, session: SessionDep
) -> ObsidianConnectionCreatedOut:
    """A key for one space (`obsidian.connect`; at most 10 not ended, 409
    `obsidian.connection_limit`)."""
    created = await ConnectionService(session).create(
        actor, body.space_id, body.name, code=body.second_factor_code
    )
    return ObsidianConnectionCreatedOut(**_out(created), secret=created.key)


@router.delete("/{connection_id}", status_code=204)
async def disconnect_obsidian(
    connection_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    """Ends one of my keys for good (idempotent)."""
    await ConnectionService(session).revoke(actor, connection_id)
    return Response(status_code=204)


def _out(row: Listed) -> dict[str, Any]:
    names = set(ObsidianConnectionOut.model_fields) - {"space_name"}
    return {name: getattr(row.connection, name) for name in names} | {"space_name": row.space_name}
