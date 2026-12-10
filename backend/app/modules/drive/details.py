"""A Drive link's details and its title's refresh (plan M11 decision 7, task 4).

- `details(actor, link_id)`: only on explicit opening, counted (`limit.count`, 429
  `drive.limited`). Which connections ask (`candidates`): the space's, only when the
  link came through it (`via_space` and its `account_id`) and the person holds
  `drive.read` there (an admin by admin power: audited); then her own, while she holds
  `drive.connect`; never another person's. Each is asked in turn, with no transaction
  open (I5), until one opens the file. None that can, a file gone and no connection at
  all answer alike: `access: false`, no file (the same body; a connection asks once
  either way). It never writes the link: the title stays what was attached. A
  connection Google refuses turns `needs_reconnect` (`notifications.access_refused`,
  the refused ones in id order, review M11 R4-3), the next one is asked.
- `refresh_title(actor, link_id, version)`: the target's edit right, then a connection
  of hers that opens the file (as above; none: 404 `drive.file_not_found`), then the
  title written under the target's and the link's lock at the version read (409
  `drive.link_version_conflict`), `drive_link.updated`."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.core.principal import PrincipalType
from app.modules.drive import attaching, limit, live, notifications, reaching
from app.modules.drive.link_models import DriveLink
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_store import title_of
from app.modules.drive.links import LinkService, Listed, ProviderFailed, target_of
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.remote import RemoteFile
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.targets import editable


@dataclass(frozen=True, slots=True)
class Details:
    listed: Listed
    access: bool
    file: RemoteFile | None


async def candidates(session: AsyncSession, actor: Actor, link: DriveLink) -> list[DriveAccount]:
    """See the module's docstring."""
    repo = DriveAccountRepository(session, actor.org_id)
    found: list[DriveAccount] = []
    if link.via_space and link.account_id is not None:
        account = await repo.of_space(link.space_id)
        if (
            account is not None
            and account.id == link.account_id
            and account.shown_state == AccountState.ACTIVE
            and await can(session, actor, Action.DRIVE_READ, link.space_id)
        ):
            await require(session, actor, Action.DRIVE_READ, link.space_id)  # audits
            found.append(account)
    if actor.principal.type == PrincipalType.USER and await can(
        session, actor, Action.DRIVE_CONNECT
    ):
        found += await repo.personal_active(actor.principal.id)
    return found


class LinkDetails:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit
        self.links = LinkService(session, self.between)

    async def details(self, actor: Actor, link_id: uuid.UUID) -> Details:
        await limit.count(self.session, actor)
        link, _ = await self.links.link(actor, link_id)
        elsewhere = await LinkRepository(self.session, actor.org_id).locked_elsewhere(link.id)
        file = await self._open(actor, link)
        return Details(Listed(link, elsewhere), file is not None, file)

    async def refresh_title(self, actor: Actor, link_id: uuid.UUID, version: int) -> Listed:
        link, resolved = await self.links.link(actor, link_id)
        number = resolved.ticket.number if resolved.ticket is not None else None
        await editable(self.session, actor, target_of(link, number))
        file = await self._open(actor, link)
        if file is None:
            raise attaching.file_not_found()
        locked, _ = await self.links.held(actor, link_id, version)
        title = title_of(file)
        if (locked.title, locked.mime, locked.is_folder) != (title, file.mime, file.is_folder):
            locked.title, locked.mime, locked.is_folder = title, file.mime, file.is_folder
            locked.version += 1
            await self.session.flush()
            await live.announce(self.session, actor, live.UPDATED, locked)
        elsewhere = await LinkRepository(self.session, actor.org_id).locked_elsewhere(locked.id)
        return Listed(locked, elsewhere)

    async def _open(self, actor: Actor, link: DriveLink) -> RemoteFile | None:
        """The file as the first of her connections that opens it gives it."""
        accesses: list[tuple[uuid.UUID, GoogleAccess]] = []
        refused: list[tuple[uuid.UUID, str]] = []
        for account in await candidates(self.session, actor, link):
            try:
                access = await reaching.access_of(self.session, account)
            except NotAuthorized as denied:
                refused.append((account.id, denied.code))
                continue
            except GoogleError as failed:
                raise ProviderFailed(code=failed.code) from None
            if access is not None:
                accesses.append((account.id, access))
        await self._refused(actor, refused)
        file_id = link.file_id
        await self.between()
        refused = []
        found = None
        for account_id, access in accesses:
            try:
                found = await reaching.client(access).get(file_id)
            except NotAuthorized as failed:
                refused.append((account_id, failed.code))
                continue
            except GoogleError as failed:
                raise ProviderFailed(code=failed.code) from None
            if found is not None:
                break
        await self._refused(actor, refused)
        return found

    async def _refused(self, actor: Actor, refused: list[tuple[uuid.UUID, str]]) -> None:
        """The connections Google refused turn `needs_reconnect`, locked in id order as
        every bulk path locks them (review M11 R4-3)."""
        for account_id, code in sorted(refused):
            await notifications.access_refused(self.session, actor.org_id, account_id, code)
