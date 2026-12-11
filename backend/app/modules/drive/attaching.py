"""Through which connection a file may be attached (plan M11 decision 7, task 4); every
refusal is the same 404 `drive.file_not_found`, as for a file Google does not give:

- a person's connection: only her own, active, while she holds `drive.connect`;
- a space's: only to targets of that space, active, and only for whoever holds
  `drive.moderate` there or for a file below a folder already linked in the space
  through it (`found_below`, judged by `below.below` before the writing transaction;
  a direct parent is judged here again).

`usable` judges the connection alone (before Google is asked: no other person's
connection is ever used to ask; an admin using a space's connection by admin power is
audited, `access.require`); `may_attach` the file too, under the target's lock.
`linked`: the file is one already linked in the space through the connection, or lies
below a folder so linked (checked at Google just before): a page taken over from it
carries its source through the same connection (task 6; the connection is judged as
ever, a space's only for targets of its space)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.errors import NotFound
from app.core.principal import PrincipalType
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.remote import RemoteFile
from app.modules.drive.targets import Resolved

FILE_NOT_FOUND = "drive.file_not_found"


def file_not_found() -> NotFound:
    return NotFound(code=FILE_NOT_FOUND)


async def usable(
    session: AsyncSession, actor: Actor, target: Resolved, account: DriveAccount | None
) -> bool:
    """Whether the connection may serve an attachment to the target; for a space's,
    whether its moderator asks (no folder needed then)."""
    if account is None or account.shown_state != AccountState.ACTIVE:
        raise file_not_found()
    if account.owner_id is not None:
        mine = actor.principal.type == PrincipalType.USER and account.owner_id == actor.principal.id
        if not mine or not await can(session, actor, Action.DRIVE_CONNECT):
            raise file_not_found()
        return True
    if account.space_id != target.space_id:
        raise file_not_found()
    if not await can(session, actor, Action.DRIVE_MODERATE, target.space_id):
        return False
    await require(session, actor, Action.DRIVE_MODERATE, target.space_id)  # audits
    return True


async def may_attach(
    session: AsyncSession,
    actor: Actor,
    target: Resolved,
    account: DriveAccount | None,
    file: RemoteFile,
    *,
    found_below: bool = False,
    linked: bool = False,
) -> None:
    if await usable(session, actor, target, account) or linked:
        return
    assert account is not None
    folders = await LinkRepository(session, actor.org_id).folders_via(target.space_id, account.id)
    if not folders or not (found_below or folders.intersection(file.parents)):
        raise file_not_found()
