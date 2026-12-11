"""The administration of linked calendars (plan M10 task 13c, `calendar.manage`; anyone
else 403): the organisation's accounts without content (`overview.py`) and its calendar
apps, the OAuth clients of purpose `calendar` (Google's: `oauth/clients.py` serves
them as the MCP ones, their secret never returned; a Google one from its template,
`google/preset.py`; the switch is `/api/admin/calendar-settings`)."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.calendars.sync.google.preset import GooglePresetIn, client_create
from app.modules.calendars.sync.overview import OverviewService
from app.modules.connectors.models import Purpose
from app.modules.oauth.callbacks import callback_url
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientCreate, ClientOut, ClientUpdate

admin = APIRouter(prefix="/admin/calendar", tags=["calendar sync"])


class AccountOverviewOut(BaseModel):
    """An account as the administration sees it: whose (`user_name`, the person's
    name), never its origin, provider login, calendar names or content. `links`,
    `conflicts`: how many it holds."""

    id: uuid.UUID
    user_id: uuid.UUID
    user_name: str
    provider: str
    state: str
    failures: int
    last_code: str | None
    next_sync_at: datetime
    links: int
    conflicts: int
    version: int


def _apps(session: SessionDep) -> ClientService:
    return ClientService(session, Purpose.CALENDAR)


def _out(client: OAuthClient) -> ClientOut:
    return ClientOut.of(client, callback_url(client.id))


@admin.get("/accounts", response_model=Page[AccountOverviewOut])
async def account_overview(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[AccountOverviewOut]:
    page = await OverviewService(session).list(actor, params)
    return Page[AccountOverviewOut](
        items=[AccountOverviewOut.model_validate(o, from_attributes=True) for o in page.items],
        next_cursor=page.next_cursor,
    )


@admin.get("/oauth-clients", response_model=Page[ClientOut])
async def list_calendar_apps(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[ClientOut]:
    page = await _apps(session).list(actor, params)
    return Page[ClientOut](items=[_out(c) for c in page.items], next_cursor=page.next_cursor)


@admin.post("/oauth-clients", response_model=ClientOut, status_code=201)
async def create_calendar_app(
    body: ClientCreate, actor: ActorDep, session: SessionDep
) -> ClientOut:
    """Register the callback it names (`callback_url`) at the provider."""
    return _out(await _apps(session).create(actor, body))


@admin.post("/oauth-clients/google", response_model=ClientOut, status_code=201)
async def create_google_app(
    body: GooglePresetIn, actor: ActorDep, session: SessionDep
) -> ClientOut:
    """A Google calendar app from the template (`google/preset.py`): only its id and
    secret; register the callback it names at Google."""
    return _out(await _apps(session).create(actor, client_create(body)))


@admin.get("/oauth-clients/{client_id}", response_model=ClientOut)
async def get_calendar_app(client_id: uuid.UUID, actor: ActorDep, session: SessionDep) -> ClientOut:
    return _out(await _apps(session).get(actor, client_id))


@admin.patch("/oauth-clients/{client_id}", response_model=ClientOut)
async def update_calendar_app(
    client_id: uuid.UUID, body: ClientUpdate, actor: ActorDep, session: SessionDep
) -> ClientOut:
    """New endpoints drop every access through it (its accounts wait for their people:
    `connectors/moving.py`)."""
    return _out(await _apps(session).update(actor, client_id, body))


@admin.delete("/oauth-clients/{client_id}", status_code=204)
async def delete_calendar_app(
    client_id: uuid.UUID,
    version: Annotated[int, Query()],
    actor: ActorDep,
    session: SessionDep,
) -> Response:
    await _apps(session).delete(actor, client_id, version)
    return Response(status_code=204)
