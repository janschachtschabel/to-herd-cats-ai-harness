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
  the refused ones in id order, review M11 R4-3), the next one is asked; so is the next
  after a passing failure (5xx, timeout, quota), which is answered (502 with the last
  code) only when no connection opened the file (review M11a MA-4).
- `refresh_title(actor, link_id, version)`: the target's edit right, then a connection
  of hers that opens the file (as above; none: 404 `drive.file_not_found`), then the
  title written under the target's and the link's lock at the version read (409
  `drive.link_version_conflict`), `drive_link.updated`.
- `rewalk(actor, link_id, version)` ("Ordner neu einlesen", task 5): counted like the
  details, the target's edit right, a folder (else 422 `drive.not_a_folder`), the first
  connection that opens it walks it (`walk.folders_under`, no transaction open), then
  the walk is written as `refresh_title` writes (version + 1, `drive_link.updated`).
- `opening(actor, link)`: the file and the access that opened it (task 5's browsing,
  task 6's take-over). It returns with no transaction open whenever it asked Google:
  connections refused during the asking are told and committed before it returns
  (review M11 R5-1), so a caller may ask Google again at once."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.errors import ValidationFailed
from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.core.principal import PrincipalType
from app.modules.drive import attaching, limit, live, notifications, reaching, walk
from app.modules.drive.link_models import DriveLink
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_store import note_walk, title_of
from app.modules.drive.links import LinkService, Listed, ProviderFailed, target_of
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.remote import RemoteFile
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.targets import editable


def not_a_folder() -> ValidationFailed:
    return ValidationFailed("The link is no folder", code="drive.not_a_folder")


@dataclass(frozen=True, slots=True)
class Opened:
    """The file as a connection of hers gives it, and that connection's access."""

    file: RemoteFile
    account_id: uuid.UUID
    access: GoogleAccess


@dataclass(frozen=True, slots=True)
class Details:
    listed: Listed
    access: bool
    file: RemoteFile | None


async def candidates(
    session: AsyncSession, actor: Actor, link: DriveLink, *, own_only: bool = False
) -> list[DriveAccount]:
    """See the module's docstring; `own_only`: her own connections alone."""
    repo = DriveAccountRepository(session, actor.org_id)
    found: list[DriveAccount] = []
    if link.via_space and link.account_id is not None and not own_only:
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

    async def rewalk(self, actor: Actor, link_id: uuid.UUID, version: int) -> Listed:
        await limit.count(self.session, actor)
        link, resolved = await self.links.link(actor, link_id)
        number = resolved.ticket.number if resolved.ticket is not None else None
        await editable(self.session, actor, target_of(link, number))
        if not link.is_folder:
            raise not_a_folder()
        opened = await self.opening(actor, link)
        if opened is None or not opened.file.is_folder:
            raise attaching.file_not_found()
        walked = await walk.folders_under(reaching.client(opened.access), opened.file.id)
        locked, _ = await self.links.held(actor, link_id, version)
        note_walk(locked, walked)
        locked.version += 1
        await self.session.flush()
        await live.announce(self.session, actor, live.UPDATED, locked)
        elsewhere = await LinkRepository(self.session, actor.org_id).locked_elsewhere(locked.id)
        return Listed(locked, elsewhere)

    async def _open(self, actor: Actor, link: DriveLink) -> RemoteFile | None:
        opened = await self.opening(actor, link)
        return opened.file if opened is not None else None

    async def opening(
        self,
        actor: Actor,
        link: DriveLink,
        *,
        only: uuid.UUID | None = None,
        own_only: bool = False,
    ) -> Opened | None:
        """The file as the first of her connections that opens it gives it (`only`:
        that connection alone, while it is one of hers; `own_only`: never the space's,
        task 6's take-over into another space)."""
        accesses: list[tuple[uuid.UUID, GoogleAccess]] = []
        refused: list[tuple[uuid.UUID, str]] = []
        failed: str | None = None  # the last passing failure (review M11a MA-4)
        for account in await candidates(self.session, actor, link, own_only=own_only):
            if only is not None and account.id != only:
                continue
            try:
                access = await reaching.access_of(self.session, account)
            except NotAuthorized as denied:
                refused.append((account.id, denied.code))
                continue
            except GoogleError as error:
                failed = error.code
                continue
            if access is not None:
                accesses.append((account.id, access))
        await tell_refused(self.session, actor, refused)
        file_id = link.file_id
        await self.between()
        refused = []
        found = None
        for account_id, access in accesses:
            try:
                file = await reaching.client(access).get(file_id)
            except NotAuthorized as denied:
                refused.append((account_id, denied.code))
                continue
            except GoogleError as error:
                failed = error.code
                continue
            if file is not None:
                found = Opened(file, account_id, access)
                break
        if refused:
            # Told in a short transaction of its own, committed at once: a caller that
            # asks Google next holds no transaction and no row lock (I5, review M11 R5-1),
            # and also when a passing failure is answered next (MA-4).
            await tell_refused(self.session, actor, refused)
            await self.between()
        if found is None and failed is not None:
            raise ProviderFailed(code=failed)
        return found


async def tell_refused(
    session: AsyncSession, actor: Actor, refused: list[tuple[uuid.UUID, str]]
) -> None:
    """The connections Google refused turn `needs_reconnect`, locked in id order as
    every bulk path locks them (review M11 R4-3)."""
    for account_id, code in sorted(set(refused)):
        await notifications.access_refused(session, actor.org_id, account_id, code)
