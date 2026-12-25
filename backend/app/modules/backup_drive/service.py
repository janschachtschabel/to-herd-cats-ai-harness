"""Backup copies in Google Drive as an owner sets them up (plan backup nach Google
Drive); every method needs `backup.manage`, judged by the router before a body is read
(404 `backup.not_found`). The copying itself is the worker's (`worker/backup_drive.py`).

- One app (`oauth_client` of purpose `backup`) and one connection per organisation.
  `connect` makes the row with its recovery key and starts Google's consent; pressed
  again it asks for the consent anew (another account is fine). The recovery key is
  kept. One this installation cannot read (another HERD_SECRET_KEY) stops `connect`
  until an owner asks for a new one (`renew_key`): with the right HERD_SECRET_KEY back
  the old one would still open the copies.
- `disconnect` revokes and forgets the access; the row, its key and the copies stay.
- `copies`, `fetch` ask Google, with no transaction open. A copy whose key is not ours
  needs the recovery key typed; a wrong one is refused here, before anything is loaded.
- `show_key` is audited; nothing audited, logged or announced holds a key, a file id or
  an address."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.core.access import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.google_transport import GoogleError, NotAuthorized
from app.modules.audit.recorder import record
from app.modules.backup_drive import keys, notices
from app.modules.backup_drive.access import GoogleFailed, access_of
from app.modules.backup_drive.client import GONE, CopiesClient
from app.modules.backup_drive.models import BackupDrive, DriveState
from app.modules.backup_drive.preset import client_create
from app.modules.backup_drive.remote import Copy
from app.modules.backup_drive.repository import BackupDriveRepository
from app.modules.backup_drive.schemas import AppIn
from app.modules.backups.live import tell_managers
from app.modules.backups.place import backup_possible
from app.modules.connectors import purposes
from app.modules.connectors.models import ConnectorScope, Purpose
from app.modules.connectors.repository import delete_connectors, shared_of
from app.modules.oauth.callbacks import callback_url
from app.modules.oauth.clients import ClientService
from app.modules.oauth.flow import FlowService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.repository import ClientRepository
from app.ops import sealing

CLOCK: Clock = SYSTEM_CLOCK  # tests set one of their own
ORIGIN = "https://www.googleapis.com"


@dataclass(frozen=True, slots=True)
class View:
    problem: str | None
    app: OAuthClient | None
    drive: BackupDrive | None


class BackupDriveAdmin:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        between: Callable[[], Awaitable[None]],
    ) -> None:
        self.session = session
        self.settings = settings
        self.between = between
        self.repo = BackupDriveRepository(session)

    async def view(self, actor: Actor) -> View:
        app = await self._app(actor)
        return View(self._problem(app), app, await self.repo.get(actor.org_id))

    def _problem(self, app: OAuthClient | None) -> str | None:
        if self.settings.secret_key is None:
            return "secrets.key_missing"
        if not backup_possible(self.settings):
            return "backup_drive.no_directory"
        if callback_url(app.id if app is not None else uuid.UUID(int=0)) is None:
            return "connector.oauth_unconfigured"
        return None

    async def _app(self, actor: Actor) -> OAuthClient | None:
        rows = await ClientRepository(self.session, actor.org_id, Purpose.BACKUP).page(None, 1)
        return rows[0] if rows else None

    async def create_app(self, actor: Actor, body: AppIn) -> View:
        await self.repo.lock_first(actor.org_id)
        if await self._app(actor) is not None:
            raise Conflict(code="backup_drive.app_exists")
        await ClientService(self.session, Purpose.BACKUP).create(actor, client_create(body))
        return await self.view(actor)

    async def remove_app(self, actor: Actor, version: int) -> None:
        """409 `oauth_client.in_use` while connected."""
        app = await self._app(actor)
        if app is None:
            raise Conflict(code="backup_drive.app_required")
        await ClientService(self.session, Purpose.BACKUP).delete(actor, app.id, version)

    async def connect(self, actor: Actor, session_id: uuid.UUID | None) -> str:
        """The address of Google's consent."""
        await self.repo.lock_first(actor.org_id)
        app = await self._app(actor)
        if app is None:
            raise Conflict(code="backup_drive.app_required")
        problem = self._problem(app)
        if problem is not None:
            raise ValidationFailed(code=problem)
        drive = await self.repo.get(actor.org_id)
        if drive is not None and drive.connector_id is not None:
            # The connector before the row, as the end of a consent locks them.
            connectors = shared_of(self.session, actor.org_id, Purpose.BACKUP)
            await connectors.get(drive.connector_id, lock=True)
        drive = await self.repo.get(actor.org_id, lock=True)
        if drive is None:
            drive = BackupDrive(org_id=actor.org_id, next_at=CLOCK.now())
            keys.give_new(drive)
            await self.repo.add(drive)
        elif keys.text_of(drive.key_ref) is None:
            raise Conflict(code="backup_drive.key_unreadable")
        if drive.connector_id is None:
            connector = await purposes.create_shared(
                self.session,
                actor,
                purpose=Purpose.BACKUP,
                origin=ORIGIN,
                oauth_client_id=app.id,
            )
            drive.connector_id = connector.id
            drive.state = DriveState.NEEDS_RECONNECT
            drive.last_code = None
            drive.version += 1
        await self.session.flush()
        return await FlowService(self.session, CLOCK).start(
            actor, session_id, ConnectorScope.SHARED, drive.connector_id, purpose=Purpose.BACKUP
        )

    async def disconnect(self, actor: Actor, version: int) -> None:
        """The connector before the row, as the end of a consent locks them."""
        drive = await self._found(actor)
        connectors = shared_of(self.session, actor.org_id, Purpose.BACKUP)
        connector_id = drive.connector_id
        connector = await connectors.get(connector_id) if connector_id is not None else None
        if connector is not None:
            await FlowService(self.session, CLOCK).disconnect(
                actor,
                ConnectorScope.SHARED,
                connector.id,
                connector.version,
                purpose=Purpose.BACKUP,
            )
        drive = await self._locked(actor, version)
        drive.connector_id = None
        drive.state = DriveState.NEEDS_RECONNECT
        drive.doing = drive.leased_until = drive.last_code = drive.fetch_code = None
        drive.fetch_id = drive.fetch_name = drive.fetch_key_ref = None
        drive.failures = 0
        drive.version += 1
        await self.session.flush()
        if connector is not None:
            await delete_connectors(self.session, [connector])
        await self._changed(actor, "backup.drive_disconnected")

    async def set_keep(self, actor: Actor, keep: int, version: int) -> View:
        drive = await self._locked(actor, version)
        if drive.keep != keep:
            drive.keep = keep
            drive.version += 1
            await self.session.flush()
            await self._changed(actor, "backup.drive_keep_set", keep=keep)
        return await self.view(actor)

    async def copy_now(self, actor: Actor) -> View:
        """The newest backup again, unless its copy still lies there."""
        drive = await self._active(actor)
        drive.archive_at = None
        drive.next_at = CLOCK.now()
        drive.failures = 0
        await self.session.flush()
        await self._changed(actor, "backup.drive_copy_requested")
        return await self.view(actor)

    async def show_key(self, actor: Actor) -> str:
        drive = await self._found(actor)
        text = keys.text_of(drive.key_ref)
        if text is None:
            raise Conflict(code="backup_drive.key_unreadable")
        await record(self.session, actor, "backup.drive_key_shown", "backup_drive", drive.id)
        return text

    async def renew_key(self, actor: Actor, version: int) -> View:
        """Only in place of one that cannot be read here."""
        drive = await self._locked(actor, version)
        if keys.text_of(drive.key_ref) is not None:
            raise Conflict(code="backup_drive.key_readable")
        keys.give_new(drive)
        drive.version += 1
        await self.session.flush()
        await self._changed(actor, "backup.drive_key_renewed")
        return await self.view(actor)

    async def key_saved(self, actor: Actor) -> View:
        drive = await self._found(actor, lock=True)
        if drive.key_saved_at is None:
            drive.key_saved_at = CLOCK.now()
            drive.version += 1
            await self.session.flush()
            await self._changed(actor, "backup.drive_key_saved")
        return await self.view(actor)

    async def copies(self, actor: Actor) -> list[tuple[Copy, bool]]:
        """The copies there, newest first, and whether our key opens it."""
        drive = await self._active(actor)
        own = drive.key_id if keys.text_of(drive.key_ref) else None

        async def ask(client: CopiesClient) -> list[Copy]:
            return await client.copies()

        return [(copy, copy.key_id == own) for copy in await self._ask(drive, ask)]

    async def fetch(self, actor: Actor, file_id: str, typed: SecretStr | None) -> View:
        """The worker loads, opens and checks the copy; it then stands among the
        archives."""
        drive = await self._active(actor)
        own = drive.key_id if keys.text_of(drive.key_ref) else None
        given: bytes | None = None
        if typed is not None and typed.get_secret_value().strip():
            try:
                given = sealing.parse_key(typed.get_secret_value())
            except sealing.KeyInvalid:
                raise ValidationFailed(code=sealing.KeyInvalid.code) from None

        async def ask(client: CopiesClient) -> Copy:
            return await client.copy(file_id)

        copy = await self._ask(drive, ask)
        if copy.key_id != own:
            if given is None:
                raise ValidationFailed(code="backup_drive.key_required")
            if sealing.key_id(given).hex() != copy.key_id:
                raise ValidationFailed(code=sealing.WrongKey.code)
        drive = await self._active(actor)
        if drive.fetch_id is not None:
            raise Conflict(code="backup_drive.fetch_running")
        drive.fetch_id, drive.fetch_name = copy.id, copy.archive
        drive.fetch_key_ref = None
        if copy.key_id != own and typed is not None:
            drive.fetch_key_ref = secrets.encrypt("".join(typed.get_secret_value().split()))
        drive.fetch_code = None
        await self.session.flush()
        await self._changed(actor, "backup.drive_fetch_requested", archive=copy.archive)
        return await self.view(actor)

    async def _ask[T](self, drive: BackupDrive, ask: Callable[[CopiesClient], Awaitable[T]]) -> T:
        """Google asked with no transaction open; a refused access is told."""
        org_id, connector_id, version = drive.org_id, drive.connector_id, drive.version
        try:
            access = await access_of(self.session, drive)
            if access is None:
                raise Conflict(code="backup_drive.not_connected")
            await self.between()
            return await ask(CopiesClient(access))
        except NotAuthorized as refused:
            await notices.refused(self.session, org_id, connector_id, refused.code, version)
            await self.between()
            raise GoogleFailed(code=refused.code) from None
        except GoogleError as failure:
            if failure.code == GONE:
                raise NotFound(code=GONE) from None
            raise GoogleFailed(code=failure.code) from None

    async def _found(self, actor: Actor, *, lock: bool = False) -> BackupDrive:
        drive = await self.repo.get(actor.org_id, lock=lock)
        if drive is None:
            raise Conflict(code="backup_drive.not_connected")
        return drive

    async def _locked(self, actor: Actor, version: int) -> BackupDrive:
        drive = await self._found(actor, lock=True)
        if drive.version != version:
            raise Conflict(
                code="backup_drive.version_conflict", details={"current_version": drive.version}
            )
        return drive

    async def _active(self, actor: Actor) -> BackupDrive:
        drive = await self._found(actor, lock=True)
        if drive.connector_id is None or drive.state != DriveState.ACTIVE:
            raise Conflict(code="backup_drive.not_connected")
        return drive

    async def _changed(self, actor: Actor, action: str, **details: object) -> None:
        drive = await self._found(actor)
        await record(self.session, actor, action, "backup_drive", drive.id, details)
        await tell_managers(self.session, actor.org_id, None)
