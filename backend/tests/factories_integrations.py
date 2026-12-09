"""The organisation's integration switches (plan M11 decision 5) and connectors of the
purposes `drive` and `mail` (decision 6), made through the services the drive and mail
modules call: `switch_on` turns switches on (`drive.connect`, `mail.connect`),
`app_of` sets up an OAuth app of a purpose with its manage right, `personal_connector`
and `space_connector` store an access of a person or of a space."""

import uuid
from typing import Any

from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors import purposes
from app.modules.connectors.models import AuthKind, Connector, Purpose
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientCreate
from app.modules.users.models import User
from tests.factories_calendar import actor_of
from tests.factories_oauth import client_body
from tests.support.oauth_stub import OAuthStub

SETTINGS = "/api/admin/integration-settings"
GOOGLE = "https://www.googleapis.com"
# Where a mail account's password goes, as the mail module spells it (task 11).
MAIL_ORIGIN = "imaps://imap.example.com:993"
PASSWORD = "app-password-1"


async def switch_on(
    admin: AsyncClient, *, drive: bool | None = True, mail: bool | None = True
) -> dict[str, Any]:
    """Sets the switches named (None: left as they are); the settings' answer."""
    version = (await admin.get(SETTINGS)).json()["version"]
    body: dict[str, Any] = {"version": version}
    if drive is not None:
        body["drive_enabled"] = drive
    if mail is not None:
        body["mail_enabled"] = mail
    r = await admin.put(SETTINGS, json=body)
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def app_of(
    session: AsyncSession, admin: User, stub: OAuthStub, purpose: Purpose, name: str = ""
) -> OAuthClient:
    body = ClientCreate.model_validate(
        client_body(stub, name=name or f"Google {purpose.value}", scopes=purpose.value)
    )
    actor = await actor_of(session, admin)
    return await ClientService(session, purpose).create(actor, body)


async def personal_connector(
    session: AsyncSession, user: User, purpose: Purpose, client: OAuthClient | None = None
) -> Connector:
    """An OAuth access through `client`, else (mail only) a password one."""
    actor = await actor_of(session, user)
    if client is not None:
        return await purposes.create_personal(
            session,
            actor,
            purpose=purpose,
            kind=AuthKind.OAUTH,
            origin=GOOGLE,
            oauth_client_id=client.id,
        )
    return await purposes.create_personal(
        session,
        actor,
        purpose=purpose,
        kind=AuthKind.PASSWORD,
        origin=MAIL_ORIGIN,
        secret=SecretStr(PASSWORD),
    )


async def space_connector(
    session: AsyncSession,
    user: User,
    space_id: uuid.UUID,
    purpose: Purpose,
    client: OAuthClient | None = None,
) -> Connector:
    """A space's OAuth access through `client`, else (mail only) a password one."""
    actor = await actor_of(session, user)
    if client is not None:
        return await purposes.create_for_space(
            session,
            actor,
            purpose=purpose,
            space_id=space_id,
            kind=AuthKind.OAUTH,
            origin=GOOGLE,
            oauth_client_id=client.id,
        )
    return await purposes.create_for_space(
        session,
        actor,
        purpose=purpose,
        space_id=space_id,
        kind=AuthKind.PASSWORD,
        origin=MAIL_ORIGIN,
        secret=SecretStr(PASSWORD),
    )
