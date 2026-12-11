"""Browsing Drive (plan M11 decision 7, task 5): a linked folder's content and, for who
manages a connection, the whole account. Both are counted (`limit.count`, with the
details and the search), ask Google with no transaction open (I5) and page by a sealed
cursor (`search_cursor`, 422 before anything is counted).

- `inside(actor, link_id, path, params)`: a folder below a linked folder. The link as
  every route reads it (404 `drive.link_not_found`), a folder (else 422
  `drive.not_a_folder`), opened as its details open it (`details.candidates`: the
  space's connection only for a link made through it, I3; then her own); `path` names
  at most `MAX_PATH` (5) folders downward, each asked at Google (`files.get`) and taken
  only when it is a folder whose `parents` hold the one before (the linked folder
  first): a stray id, a file or a forged path answers 404 `drive.file_not_found`, as a
  folder no connection of hers opens does. The listing is that folder's children. The
  cursor is bound to the person, the link and the path, and names the connection that
  opened the first page (it must still be one of hers); the path is checked again on
  every page.
- `pick(actor, account_id, folder_id, q, params)`: the whole account (its root, a
  folder or a search by name, `files.list`), only for who manages the connection
  (`AccountService.managed`: her own, while she holds `drive.connect`, so a guest or
  the switch off reads it as not there (review M11 R5-3); a space's with
  `drive.moderate`, an admin outside the space audited; anyone else 404
  `drive.account_not_found`). A connection
  not active answers 409 `drive.account_unavailable` with `details.state`; Google
  refusing its access turns it `needs_reconnect` (told) and answers the same. The
  cursor is bound to the person, the account, the folder and the text.

Names come back to the caller only; never into a log, an error or an audit (I1)."""

import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.google_api import GoogleError, NotAuthorized
from app.core.pagination import PageParams
from app.modules.drive import attaching, ids, limit, reaching
from app.modules.drive.accounts import NOT_FOUND, AccountService
from app.modules.drive.client import DriveClient, FileUnavailable
from app.modules.drive.details import LinkDetails, Opened, not_a_folder, tell_refused
from app.modules.drive.links import ProviderFailed
from app.modules.drive.models import AccountState
from app.modules.drive.remote import Listing, RemoteFile
from app.modules.drive.search_cursor import seal, text_of, unseal

MAX_PATH = 5
INSIDE = "drive-inside"
PICK = "drive-pick"
ROOT = "root"


@dataclass(frozen=True, slots=True)
class Browsed:
    files: tuple[RemoteFile, ...]
    next_cursor: str | None
    truncated: bool


def _checked(path: Sequence[str]) -> list[str]:
    if len(path) > MAX_PATH:
        raise ValidationFailed("At most five folders", code="validation_failed")
    try:
        return [ids.file_id(step) for step in path]
    except ids.InvalidId:
        raise ValidationFailed("Invalid id", code="validation_failed") from None


def asked_text(q: str | None) -> str | None:
    if q is None:
        return None
    try:
        return ids.search_text(q)
    except (ids.InvalidQuery, ids.InvalidId):
        raise ValidationFailed("Invalid search text", code="validation_failed") from None


def _unavailable(state: str) -> Conflict:
    return Conflict(code="drive.account_unavailable", details={"state": state})


class Browse:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit
        self.details = LinkDetails(session, self.between)

    async def inside(
        self, actor: Actor, link_id: uuid.UUID, path: Sequence[str], params: PageParams
    ) -> Browsed:
        steps = _checked(path)
        binding = (str(actor.principal), str(link_id), *steps)
        only: uuid.UUID | None = None
        token: str | None = None
        if params.cursor:
            state = unseal(INSIDE, binding, params.cursor)
            only, token = _account_of(state), text_of(state, "t")
        await limit.count(self.session, actor)
        link, _ = await self.details.links.link(actor, link_id)
        if not link.is_folder:
            raise not_a_folder()
        opened = await self.details.opening(actor, link, only=only)
        if opened is None or not opened.file.is_folder:
            raise attaching.file_not_found()
        client = reaching.client(opened.access, page_size=params.limit)
        listing = await self._asked(actor, opened, client, steps, token)
        following = None
        if listing.next_page is not None:
            following = seal(INSIDE, binding, {"a": str(opened.account_id), "t": listing.next_page})
        return Browsed(listing.files, following, listing.truncated)

    async def _asked(
        self,
        actor: Actor,
        opened: Opened,
        client: DriveClient,
        steps: Sequence[str],
        token: str | None,
    ) -> Listing:
        parent = opened.file.id
        try:
            for step in steps:
                found = await client.get(step)
                if found is None or not found.is_folder or parent not in found.parents:
                    raise attaching.file_not_found()
                parent = found.id
            return await client.children(parent, token)
        except FileUnavailable:
            raise attaching.file_not_found() from None
        except NotAuthorized as refused:
            await tell_refused(self.session, actor, [(opened.account_id, refused.code)])
            await self.between()  # told for good: the error rolls the request back
            raise attaching.file_not_found() from None
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None

    async def pick(
        self,
        actor: Actor,
        account_id: uuid.UUID,
        folder_id: str | None,
        q: str | None,
        params: PageParams,
    ) -> Browsed:
        folder = _checked([folder_id])[0] if folder_id is not None else None
        text = asked_text(q)
        binding = (str(actor.principal), str(account_id), folder or "", text or "")
        token = text_of(unseal(PICK, binding, params.cursor), "t") if params.cursor else None
        await limit.count(self.session, actor)
        account = await AccountService(self.session).managed(actor, account_id)
        if account.owner_id is not None and not await can(
            self.session, actor, Action.DRIVE_CONNECT
        ):
            # Her own access serves her only while she holds `drive.connect` (a guest
            # or the switch off: as if it were not there; review M11 R5-3).
            raise NotFound(code=NOT_FOUND)
        if account.shown_state != AccountState.ACTIVE:
            raise _unavailable(account.shown_state)
        try:
            access = await reaching.access_of(self.session, account)
        except NotAuthorized as refused:
            await tell_refused(self.session, actor, [(account.id, refused.code)])
            await self.between()
            raise _unavailable(AccountState.NEEDS_RECONNECT) from None
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
        if access is None:
            raise _unavailable(AccountState.NEEDS_RECONNECT)
        await self.between()
        client = reaching.client(access, page_size=params.limit)
        try:
            if text is not None:
                listing = await client.find(text, folder, token)
            else:
                listing = await client.children(folder or ROOT, token)
        except FileUnavailable:
            raise attaching.file_not_found() from None
        except NotAuthorized as refused:
            await tell_refused(self.session, actor, [(account.id, refused.code)])
            await self.between()  # told for good: the error rolls the request back
            raise _unavailable(AccountState.NEEDS_RECONNECT) from None
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
        following = seal(PICK, binding, {"t": listing.next_page}) if listing.next_page else None
        return Browsed(listing.files, following, listing.truncated)


def _account_of(state: dict[str, object]) -> uuid.UUID:
    found = state.get("a")
    try:
        if not isinstance(found, str):
            raise ValueError
        return uuid.UUID(found)
    except ValueError:
        raise ValidationFailed("Invalid cursor", code="validation_failed") from None
