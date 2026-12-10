"""Routes of the mail apps (plan M11 task 10, `apps.py`, `gmail/preset.py`): the
administration's (`/api/admin/mail/oauth-clients`, `mail.manage`: list, one, a Gmail
app from the template, change, delete; the secret never returned, a new endpoint
leaves the mailboxes through it waiting, `connectors/moving.py`) and the person's pick
list (`/api/mail/apps`, `mail.connect`: id and name). Content routes: `COUNTED`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.connectors.models import Purpose
from app.modules.mail.apps import list_apps
from app.modules.mail.gmail.preset import MailGoogleAppIn, google_mail
from app.modules.oauth.callbacks import callback_url
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientOut, ClientUpdate

admin_apps = APIRouter(prefix="/admin/mail/oauth-clients", tags=["mail"])
apps = APIRouter(prefix="/mail/apps", tags=["mail"])


class MailAppOut(BaseModel):
    """A mail app to connect through (`oauth_client_id` of a connection): id and name."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


def _apps(session: SessionDep) -> ClientService:
    return ClientService(session, Purpose.MAIL)


def _out(client: OAuthClient) -> ClientOut:
    return ClientOut.of(client, callback_url(client.id))


@apps.get("", response_model=Page[MailAppOut])
async def list_mail_apps(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[MailAppOut]:
    page = await list_apps(session, actor, params)
    return Page[MailAppOut](
        items=[MailAppOut.model_validate(a) for a in page.items], next_cursor=page.next_cursor
    )


@admin_apps.get("", response_model=Page[ClientOut])
async def list_mail_oauth_clients(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ClientOut]:
    page = await _apps(session).list(actor, params)
    return Page[ClientOut](items=[_out(c) for c in page.items], next_cursor=page.next_cursor)


@admin_apps.post("/google", response_model=ClientOut, status_code=201)
async def create_mail_google_app(
    body: MailGoogleAppIn, actor: ActorDep, session: SessionDep
) -> ClientOut:
    """A Gmail app from the template: register the callback it names at Google."""
    return _out(await _apps(session).create(actor, google_mail(body)))


@admin_apps.get("/{client_id}", response_model=ClientOut)
async def get_mail_oauth_client(
    client_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> ClientOut:
    return _out(await _apps(session).get(actor, client_id))


@admin_apps.patch("/{client_id}", response_model=ClientOut)
async def update_mail_oauth_client(
    client_id: uuid.UUID, body: ClientUpdate, actor: ActorDep, session: SessionDep
) -> ClientOut:
    return _out(await _apps(session).update(actor, client_id, body))


@admin_apps.delete("/{client_id}", status_code=204)
async def delete_mail_oauth_client(
    client_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    await _apps(session).delete(actor, client_id, version)
    return Response(status_code=204)
