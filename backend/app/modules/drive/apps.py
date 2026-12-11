"""The Drive apps (review M11 R3-7, as the calendar's `sync/google/preset.py` and
`sync/apps.py`): the organisation's OAuth clients of purpose `drive`.

- `client_create(body)`: a Google Drive app from the template, the administration naming
  only its id and secret; Google's endpoints and issuer (`core/google_oauth.py`) and the
  one scope `drive.readonly` (decision 8; the purpose adds `access_type=offline`,
  `prompt=consent`, `connectors/rules.py`). Served by `ClientService(session,
  Purpose.DRIVE)` with `drive.manage`, audited as every OAuth app.
- `list_apps`: the apps a person may connect through, by id and name only, for whoever
  holds `drive.connect` (403 otherwise); endpoints, client id and secret stay with the
  administration."""

import uuid
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.google_oauth import (
    AUTHORIZATION_ENDPOINT,
    ISSUER,
    REVOCATION_ENDPOINT,
    TOKEN_ENDPOINT,
)
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.ai.schemas import SecretIn
from app.modules.connectors.models import Purpose
from app.modules.drive.client import SCOPE
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.schemas import ClientCreate, ClientId, Name


class DriveGoogleAppIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    client_id: ClientId
    client_secret: SecretIn


def client_create(body: DriveGoogleAppIn) -> ClientCreate:
    return ClientCreate(
        name=body.name,
        authorization_endpoint=AUTHORIZATION_ENDPOINT,
        token_endpoint=TOKEN_ENDPOINT,
        revocation_endpoint=REVOCATION_ENDPOINT,
        client_id=body.client_id,
        client_secret=body.client_secret,
        scopes=SCOPE,
        issuer=ISSUER,
    )


@dataclass(frozen=True, slots=True)
class DriveApp:
    id: uuid.UUID
    name: str


async def list_apps(
    session: AsyncSession, actor: Actor, params: PageParams
) -> pagination.Page[DriveApp]:
    after = decode_id_cursor(params.cursor) if params.cursor else None  # 422 before 403
    await require(session, actor, Action.DRIVE_CONNECT)
    rows = await ClientRepository(session, actor.org_id, Purpose.DRIVE).page(
        after, params.limit + 1
    )
    apps = [DriveApp(row.id, row.name) for row in rows]
    return pagination.id_page(apps, params.limit, lambda app: app.id)
