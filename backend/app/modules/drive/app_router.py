"""Routes of the Drive apps (review M11 R3-7, `apps.py`): the administration's
(`/api/admin/drive/oauth-clients`, `drive.manage`: list, one, a Google app from the
template, change, delete; the secret never returned, a new endpoint disconnects the
connections through it, `connectors/moving.py`) and the person's pick list
(`/api/drive/apps`, `drive.connect`: id and name). Content routes: `COUNTED`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.connectors.models import Purpose
from app.modules.drive.apps import DriveGoogleAppIn, client_create, list_apps
from app.modules.oauth.callbacks import callback_url
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientOut, ClientUpdate

admin_apps = APIRouter(prefix="/admin/drive/oauth-clients", tags=["drive"])
apps = APIRouter(prefix="/drive/apps", tags=["drive"])


class DriveAppOut(BaseModel):
    """A Drive app to connect through (`oauth_client_id` of a connection): id and name."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


def _apps(session: SessionDep) -> ClientService:
    return ClientService(session, Purpose.DRIVE)


def _out(client: OAuthClient) -> ClientOut:
    return ClientOut.of(client, callback_url(client.id))


@apps.get("", response_model=Page[DriveAppOut])
async def list_drive_apps(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[DriveAppOut]:
    page = await list_apps(session, actor, params)
    return Page[DriveAppOut](
        items=[DriveAppOut.model_validate(a) for a in page.items], next_cursor=page.next_cursor
    )


@admin_apps.get("", response_model=Page[ClientOut])
async def list_drive_oauth_clients(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ClientOut]:
    page = await _apps(session).list(actor, params)
    return Page[ClientOut](items=[_out(c) for c in page.items], next_cursor=page.next_cursor)


@admin_apps.post("/google", response_model=ClientOut, status_code=201)
async def create_drive_google_app(
    body: DriveGoogleAppIn, actor: ActorDep, session: SessionDep
) -> ClientOut:
    """A Google Drive app from the template: register the callback it names at Google."""
    return _out(await _apps(session).create(actor, client_create(body)))


@admin_apps.get("/{client_id}", response_model=ClientOut)
async def get_drive_oauth_client(
    client_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> ClientOut:
    return _out(await _apps(session).get(actor, client_id))


@admin_apps.patch("/{client_id}", response_model=ClientOut)
async def update_drive_oauth_client(
    client_id: uuid.UUID, body: ClientUpdate, actor: ActorDep, session: SessionDep
) -> ClientOut:
    return _out(await _apps(session).update(actor, client_id, body))


@admin_apps.delete("/{client_id}", status_code=204)
async def delete_drive_oauth_client(
    client_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    await _apps(session).delete(actor, client_id, version)
    return Response(status_code=204)
