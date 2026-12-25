"""The one Google app (`oauth_client` of purpose `backup`) of an organisation's backup
copies, and why the copies cannot be set up here (`problem`).

Its secret can be entered anew in place: after a restore under another HERD_SECRET_KEY
nobody can read it, and the app has to stay the same row, as its id is in the redirect
address registered at Google."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.core.access import Actor
from app.core.config import Settings
from app.core.errors import Conflict
from app.modules.ai.schemas import SecretIn
from app.modules.backup_drive.preset import client_create
from app.modules.backup_drive.schemas import AppIn, AppSecretIn
from app.modules.backups.place import backup_possible
from app.modules.connectors.models import Purpose
from app.modules.oauth.callbacks import callback_url
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.schemas import ClientUpdate


def problem(settings: Settings, app: OAuthClient | None) -> str | None:
    """A code, None when nothing is in the way."""
    if settings.secret_key is None:
        return "secrets.key_missing"
    if not backup_possible(settings):
        return "backup_drive.no_directory"
    if callback_url(app.id if app is not None else uuid.UUID(int=0)) is None:
        return "connector.oauth_unconfigured"
    if app is not None and not _secret_readable(app):
        return "backup_drive.app_secret_unreadable"
    return None


def _secret_readable(app: OAuthClient) -> bool:
    if app.client_secret_ref is None:
        return True
    try:
        secrets.resolve(app.client_secret_ref)
    except secrets.SecretUnavailable:
        return False
    return True


class BackupApps:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.clients = ClientService(session, Purpose.BACKUP)

    async def get(self, actor: Actor) -> OAuthClient | None:
        rows = await ClientRepository(self.session, actor.org_id, Purpose.BACKUP).page(None, 1)
        return rows[0] if rows else None

    async def required(self, actor: Actor) -> OAuthClient:
        app = await self.get(actor)
        if app is None:
            raise Conflict(code="backup_drive.app_required")
        return app

    async def create(self, actor: Actor, body: AppIn) -> None:
        if await self.get(actor) is not None:
            raise Conflict(code="backup_drive.app_exists")
        await self.clients.create(actor, client_create(body))

    async def change_secret(self, actor: Actor, body: AppSecretIn) -> None:
        app = await self.required(actor)
        secret = SecretIn(value=body.client_secret)
        update = ClientUpdate(version=body.version, client_secret=secret)
        await self.clients.update(actor, app.id, update)

    async def remove(self, actor: Actor, version: int) -> None:
        """409 `oauth_client.in_use` while connected."""
        app = await self.required(actor)
        await self.clients.delete(actor, app.id, version)
