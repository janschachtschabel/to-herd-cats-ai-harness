"""Routes of the backup copies in Google Drive (`/api/backups/drive`), only for
`backup.manage` (owners); anyone else gets 404 `backup.not_found`, judged before a body
is read. Writes are `COUNTED`."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.modules.auth.deps import ActorDep, AuthDep, SessionDep, SettingsDep
from app.modules.backup_drive import keys
from app.modules.backup_drive.models import BackupDrive
from app.modules.backup_drive.schemas import (
    AppIn,
    AppOut,
    AppSecretIn,
    BackupDriveOut,
    ConsentOut,
    CopiesOut,
    CopyingOut,
    CopyOut,
    FetchIn,
    KeyOut,
    SettingsIn,
    VersionIn,
)
from app.modules.backup_drive.service import BackupDriveAdmin, View
from app.modules.backups.guard import require_backup_manage
from app.modules.oauth.callbacks import callback_url


async def _guard(actor: ActorDep, session: SessionDep) -> None:
    await require_backup_manage(session, actor)


router = APIRouter(prefix="/backups/drive", tags=["backups"], dependencies=[Depends(_guard)])


def _admin(session: SessionDep, settings: SettingsDep) -> BackupDriveAdmin:
    return BackupDriveAdmin(session, settings, session.commit)


AdminDep = Annotated[BackupDriveAdmin, Depends(_admin)]


def _copying(drive: BackupDrive) -> CopyingOut:
    names = CopyingOut.model_fields.keys() - {"connected", "key_readable"}
    return CopyingOut(
        connected=drive.connector_id is not None,
        key_readable=keys.text_of(drive.key_ref) is not None,
        **{name: getattr(drive, name) for name in names},
    )


def _out(view: View) -> BackupDriveOut:
    app = view.app
    return BackupDriveOut(
        problem=view.problem,
        app=None
        if app is None
        else AppOut(
            id=app.id,
            client_id=app.client_id,
            callback_url=callback_url(app.id),
            version=app.version,
        ),
        copying=None if view.drive is None else _copying(view.drive),
    )


@router.get("", response_model=BackupDriveOut)
async def get_backup_drive(actor: ActorDep, admin: AdminDep) -> BackupDriveOut:
    return _out(await admin.view(actor))


@router.post("/app", response_model=BackupDriveOut, status_code=201)
async def create_backup_drive_app(body: AppIn, actor: ActorDep, admin: AdminDep) -> BackupDriveOut:
    """The Google app the copies go through: register the callback it names at Google."""
    return _out(await admin.create_app(actor, body))


@router.patch("/app", response_model=BackupDriveOut)
async def change_backup_drive_app_secret(
    body: AppSecretIn, actor: ActorDep, admin: AdminDep
) -> BackupDriveOut:
    """The client secret anew; the app and its callback stay."""
    return _out(await admin.change_app_secret(actor, body))


@router.delete("/app", status_code=204)
async def delete_backup_drive_app(
    version: Annotated[int, Query()], actor: ActorDep, admin: AdminDep
) -> Response:
    await admin.remove_app(actor, version)
    return Response(status_code=204)


@router.post("/connect", response_model=ConsentOut)
async def connect_backup_drive(actor: ActorDep, auth: AuthDep, admin: AdminDep) -> ConsentOut:
    """Google's consent page; it returns to `/admin/backup?status=…`."""
    return ConsentOut(authorization_url=await admin.connect(actor, auth.session_id))


@router.delete("/connect", status_code=204)
async def disconnect_backup_drive(
    version: Annotated[int, Query()], actor: ActorDep, admin: AdminDep
) -> Response:
    await admin.disconnect(actor, version)
    return Response(status_code=204)


@router.put("/settings", response_model=BackupDriveOut)
async def set_backup_drive_settings(
    body: SettingsIn, actor: ActorDep, admin: AdminDep
) -> BackupDriveOut:
    return _out(await admin.set_keep(actor, body.keep, body.version))


@router.post("/copy", response_model=BackupDriveOut, status_code=202)
async def copy_backup_to_drive(actor: ActorDep, admin: AdminDep) -> BackupDriveOut:
    return _out(await admin.copy_now(actor))


@router.get("/copies", response_model=CopiesOut)
async def list_drive_copies(actor: ActorDep, admin: AdminDep) -> CopiesOut:
    """Asks Google: the copies in the folder, at most `client.MAX_COPIES`."""
    return CopiesOut(
        items=[
            CopyOut(
                id=copy.id,
                archive=copy.archive,
                bytes=copy.size,
                created_at=copy.made_at,
                own_key=own,
            )
            for copy, own in await admin.copies(actor)
        ]
    )


@router.post("/fetch", response_model=BackupDriveOut, status_code=202)
async def fetch_drive_copy(body: FetchIn, actor: ActorDep, admin: AdminDep) -> BackupDriveOut:
    """A worker loads, decrypts and checks the copy; it then is one of the archives."""
    return _out(await admin.fetch(actor, body.id, body.key))


@router.post("/key", response_model=KeyOut)
async def show_backup_drive_key(actor: ActorDep, admin: AdminDep, response: Response) -> KeyOut:
    """The recovery key, to write down. A POST, as it leaves an audit entry."""
    response.headers["Cache-Control"] = "no-store"
    return KeyOut(key=await admin.show_key(actor))


@router.post("/key/new", response_model=BackupDriveOut)
async def renew_backup_drive_key(
    body: VersionIn, actor: ActorDep, admin: AdminDep
) -> BackupDriveOut:
    """In place of a key this installation cannot read; else 409."""
    return _out(await admin.renew_key(actor, body.version))


@router.post("/key/saved", response_model=BackupDriveOut)
async def confirm_backup_drive_key(actor: ActorDep, admin: AdminDep) -> BackupDriveOut:
    return _out(await admin.key_saved(actor))
