"""Drive links of pages, tickets and spaces (plan M11 decision 7, task 4).

- Lists (`list_for`): the target read as its own route reads it (I4: unseen, the
  target's 404); each link with only its stored fields, the link to Google built from
  its id and whether the same file is locked for AI elsewhere (`Listed`). Google is
  never asked for a list.
- Attaching (`attach`): the target's edit right and the connection judged first
  (`attaching.usable`: no other person's connection is ever used to ask), the
  connection's access read, the transaction committed (`between`), then Google asked
  with none open (I5): the file (`files.get`; one Google does not give is 404
  `drive.file_not_found`) and, through a space's connection for someone without
  `drive.moderate`, whether it lies below a folder linked there (`below.below`); a
  folder is walked (`walk.folders_under`, task 5) only once the attachment is admitted
  and the target has room for it (looked at, then committed: a refused attachment asks
  Google for nothing more, review M11 R5-2); then the write (`link_store.LinkStore`).
- By id (`_link`): a link whose target the person cannot read answers like an unknown
  id, 404 `drive.link_not_found`, on every route. Detaching needs the target's edit
  right, and for a link locked for AI also `drive.moderate` in its space (403 like the
  lock's own change: review M11 R4-1, else an editor lifted the lock by detaching and
  attaching again); the lock for AI (`lock`) `drive.moderate` in the link's space and the version
  read (409 `drive.link_version_conflict`), audited `drive.link_locked` (ids and the
  lock, never the title).
- `adopt_orphans`: a new space connection's consent takes the space's links whose
  connection went and which came through a space connection (decision 3).
Details and the title's refresh: `details.py`."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import AppError, Conflict, NotFound
from app.core.google_api import GoogleAccess, GoogleError
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.audit.recorder import record
from app.modules.drive import attaching, ids, live, reaching, walk
from app.modules.drive.below import below
from app.modules.drive.link_models import DriveLink, Target, TargetKind
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_store import LinkStore, room
from app.modules.drive.models import DriveAccount
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.targets import Resolved, editable, readable

__all__ = ["LinkService", "LinkStore", "Listed", "adopt_orphans", "below"]

LOCKED = "drive.link_locked"


class ProviderFailed(AppError):
    """Google failed or refused (its code, never its words)."""

    status_code = 502
    code = "google.unavailable"


@dataclass(frozen=True, slots=True)
class Listed:
    link: DriveLink
    locked_elsewhere: bool


def link_not_found() -> NotFound:
    return NotFound(code="drive.link_not_found")


def target_of(link: DriveLink, number: int | None) -> Target:
    if link.page_id is not None:
        return Target(TargetKind.PAGE, link.page_id)
    if link.ticket_id is not None:
        assert number is not None
        return Target(TargetKind.TICKET, number)
    return Target(TargetKind.SPACE, link.space_id)


async def adopt_orphans(session: AsyncSession, account: DriveAccount) -> int:
    """See the module's docstring; how many were taken."""
    if account.space_id is None:
        return 0
    taken = await LinkRepository(session, account.org_id).adopt(account.space_id, account.id)
    return len(taken)


class LinkService:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit

    def _repo(self, actor: Actor) -> LinkRepository:
        return LinkRepository(self.session, actor.org_id)

    async def list_for(self, actor: Actor, target: Target, params: PageParams) -> Page[Listed]:
        resolved = await readable(self.session, actor, target)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).page(resolved.kind, resolved.id, after, params.limit + 1)
        listed = [Listed(link, elsewhere) for link, elsewhere in rows]
        return id_page(listed, params.limit, lambda i: i.link.id)

    async def attach(
        self,
        actor: Actor,
        target: Target,
        account_id: uuid.UUID,
        file_id: str,
        *,
        no_ai: bool = False,
    ) -> DriveLink:
        resolved = await editable(self.session, actor, target)
        account = await DriveAccountRepository(self.session, actor.org_id).get(account_id)
        moderates = await attaching.usable(self.session, actor, resolved, account)
        assert account is not None
        folders: set[str] = set()
        if not moderates:
            folders = await self._repo(actor).folders_via(resolved.space_id, account.id)
            if not folders:
                raise attaching.file_not_found()
        access = await self._access(account)
        await self.between()
        client = reaching.client(access)
        try:
            file = await client.get(ids.file_id(file_id))
            if file is None:
                raise attaching.file_not_found()
            found_below = not moderates and await below(client, folders, file)
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
        if not (moderates or found_below):
            raise attaching.file_not_found()  # as `may_attach` judges it
        walked = None
        if file.is_folder:
            # A folder is walked only once the attachment is admitted (review M11 R5-2).
            await room(self._repo(actor), resolved, file.id, lock=False)
            await self.between()
            walked = await walk.folders_under(client, file.id)
        store = LinkStore(self.session)
        return await store.store(
            actor, target, account.id, file, below=found_below, no_ai=no_ai, walked=walked
        )

    async def _access(self, account: DriveAccount) -> GoogleAccess:
        try:
            access = await reaching.access_of(self.session, account)
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
        if access is None:
            raise attaching.file_not_found()
        return access

    async def link(self, actor: Actor, link_id: uuid.UUID) -> tuple[DriveLink, Resolved]:
        """The link if its target is readable, else 404 `drive.link_not_found`."""
        repo = self._repo(actor)
        found = await repo.get(link_id)
        if found is None:
            raise link_not_found()
        number = await repo.ticket_number(found.ticket_id) if found.ticket_id else None
        try:
            resolved = await readable(self.session, actor, target_of(found, number))
        except NotFound:
            raise link_not_found() from None
        return found, resolved

    async def held(
        self, actor: Actor, link_id: uuid.UUID, version: int | None = None
    ) -> tuple[DriveLink, Resolved]:
        """The link, its target held for a change (the target's edit right), the link
        locked; with `version`, the version read."""
        found, _ = await self.link(actor, link_id)
        number = await self._repo(actor).ticket_number(found.ticket_id) if found.ticket_id else None
        resolved = await editable(self.session, actor, target_of(found, number), lock=True)
        locked = await self._repo(actor).get(link_id, lock=True)
        if locked is None:
            raise link_not_found()
        check_version(locked, version)
        return locked, resolved

    async def detach(self, actor: Actor, link_id: uuid.UUID) -> None:
        found, resolved = await self.held(actor, link_id)
        if found.no_ai:
            await require(self.session, actor, Action.DRIVE_MODERATE, found.space_id)
        await live.announce(self.session, actor, live.DELETED, found, resolved.ticket)
        await self._repo(actor).delete(found)

    async def lock(self, actor: Actor, link_id: uuid.UUID, no_ai: bool, version: int) -> Listed:
        found, _ = await self.link(actor, link_id)
        await require(self.session, actor, Action.DRIVE_MODERATE, found.space_id)
        locked = await self._repo(actor).get(link_id, lock=True)
        if locked is None:
            raise link_not_found()
        check_version(locked, version)
        if locked.no_ai != no_ai:
            locked.no_ai = no_ai
            locked.version += 1
            await self.session.flush()
            details = {"no_ai": no_ai, "space_id": str(locked.space_id)}
            await record(self.session, actor, LOCKED, "drive_link", locked.id, details)
            await live.announce(self.session, actor, live.UPDATED, locked)
        return Listed(locked, await self._repo(actor).locked_elsewhere(locked.id))


def check_version(link: DriveLink, version: int | None) -> None:
    if version is not None and link.version != version:
        raise Conflict(
            code="drive.link_version_conflict", details={"current_version": link.version}
        )
