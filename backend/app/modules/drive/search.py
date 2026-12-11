"""The Drive search over linked folders (plan M11 decision 9, task 5): `GET
/api/drive/search?q=` asks Google (`fullText contains`) below the folder links she
reads, live, never walking (the folders are those the link's last walk found,
`drive_link.folder_ids`, else the folder alone).

- Which links: the folder links she reads (`sight.readable_links_sql`: member spaces
  only, never admin power), oldest first, at most `MAX_LINKS`. Each is searched through
  one connection, as decision 7 says (`details.candidates`): the space's when the link
  came through it and she holds `drive.read` there; else her own, the one it was
  attached through when it is hers, else her first active one; never another person's.
  A link no connection of hers reaches is not searched (she could not open it either).
- Requests (`search_plan.py`): per connection its folders (each once, in the links'
  order), packed into requests of at most 40 folders that fit Google's query
  (`ids.pack`, `ids.fits`); at most `MAX_REQUESTS` (8) requests in all, the
  connections in the order their first link comes. More: the answer is `truncated`,
  on every page. A page of the answer is
  one page of Google's answer to one request; an empty one asks on, at most
  `ASKS_PER_PAGE` requests per call.
- The cursor (`search_cursor`, bound to the person and the text) holds the request's
  number, Google's page token, the folders Google said were gone (a bit mask) and a
  digest of the requests; requests laid out otherwise since (a link, a walk, a
  connection changed) answer 409 `drive.search_changed`: search again.
- A hit names the link whose folder holds it (the oldest), read again after Google
  answered (a link she no longer reads drops its hits), and the file as Google gives
  it. Hits through a space's connection count only from a folder that still lies
  below its linked folder, checked upward live after the search (`search_check`,
  review M11 R5-4: the walk is only the last one); what the check's budget leaves
  unjudged is dropped and makes the answer `truncated`. A personal connection's hits
  are not checked (its owner reaches her own files anyway). A connection Google
  refuses is told (`needs_reconnect`, in id order) and its requests left out
  (`truncated`); any other failure at Google is 502.
- Counted with the details and browsing (`limit.count`, 429 `drive.limited`)."""

import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import Conflict
from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.core.pagination import PageParams
from app.modules.drive import ids, limit, reaching, search_check
from app.modules.drive.browse import asked_text
from app.modules.drive.details import tell_refused
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.links import Listed, ProviderFailed
from app.modules.drive.remote import Listing, RemoteFile
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.search_cursor import number_of, seal, text_of, unseal
from app.modules.drive.search_plan import MAX_LINKS, MAX_REQUESTS, Plan, Request, digest, plan

__all__ = ["MAX_LINKS", "MAX_REQUESTS", "DriveSearch", "Found", "Hit", "still_below"]

SEARCH = "drive-search"
ASKS_PER_PAGE = 8


@dataclass(frozen=True, slots=True)
class Hit:
    listed: Listed
    file: RemoteFile


@dataclass(frozen=True, slots=True)
class Found:
    hits: list[Hit]
    next_cursor: str | None
    truncated: bool


@dataclass
class _At:
    """Where the search stands: request `n`, Google's `token`, the `mask` of folders
    of that request Google said were gone."""

    n: int = 0
    token: str | None = None
    mask: int = 0

    def advance(self) -> None:
        self.n, self.token, self.mask = self.n + 1, None, 0


class DriveSearch:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit

    async def search(self, actor: Actor, q: str, params: PageParams) -> Found:
        text = asked_text(q)
        assert text is not None
        binding = (str(actor.principal), text)
        at, carried = _At(), None
        if params.cursor:
            state = unseal(SEARCH, binding, params.cursor)
            at = _At(
                number_of(state, "n", below=MAX_REQUESTS),
                text_of(state, "t"),
                number_of(state, "m", below=1 << ids.MAX_FOLDERS),
            )
            carried = text_of(state, "d", limit=64)
        await limit.count(self.session, actor)
        laid = await plan(self.session, actor, text)
        laid_out = digest(laid.requests)
        if carried is not None and carried != laid_out:
            raise Conflict(code="drive.search_changed")
        accesses, refused = await self._accesses(actor, laid.requests[at.n :])
        await self.between()
        found, truncated = await self._ask(laid.requests, accesses, refused, text, at, params)
        below, unjudged = await still_below(laid, accesses, refused, found)
        await tell_refused(self.session, actor, refused)
        hits = await self._hits(actor, laid, found, below)
        following = None
        if at.n < len(laid.requests):
            payload = {"n": at.n, "t": at.token, "m": at.mask, "d": laid_out}
            following = seal(SEARCH, binding, payload)
        return Found(hits, following, laid.truncated or truncated or unjudged)

    async def _accesses(
        self, actor: Actor, requests: Sequence[Request]
    ) -> tuple[dict[uuid.UUID, GoogleAccess], list[tuple[uuid.UUID, str]]]:
        repo = DriveAccountRepository(self.session, actor.org_id)
        accesses: dict[uuid.UUID, GoogleAccess] = {}
        refused: list[tuple[uuid.UUID, str]] = []
        for account_id in dict.fromkeys(r.account_id for r in requests):
            account = await repo.get(account_id)
            if account is None:
                continue
            try:
                access = await reaching.access_of(self.session, account)
            except NotAuthorized as denied:
                refused.append((account_id, denied.code))
                continue
            except GoogleError as failed:
                raise ProviderFailed(code=failed.code) from None
            if access is not None:
                accesses[account_id] = access
        return accesses, refused

    async def _ask(
        self,
        requests: Sequence[Request],
        accesses: dict[uuid.UUID, GoogleAccess],
        refused: list[tuple[uuid.UUID, str]],
        text: str,
        at: _At,
        params: PageParams,
    ) -> tuple[list[tuple[Request, RemoteFile]], bool]:
        found: list[tuple[Request, RemoteFile]] = []
        truncated = False
        asks = 0
        while at.n < len(requests) and asks < ASKS_PER_PAGE and not found:
            request = requests[at.n]
            access = accesses.get(request.account_id)
            folders = [f for i, f in enumerate(request.folders) if not at.mask >> i & 1]
            if access is None or not folders:
                truncated = truncated or access is None
                at.advance()
                continue
            asks += 1
            try:
                listing = await reaching.client(access, page_size=params.limit).search(
                    text, folders, at.token
                )
            except NotAuthorized as denied:
                refused.append((request.account_id, denied.code))
                accesses.pop(request.account_id)
                truncated = True
                at.advance()
                continue
            except GoogleError as failed:
                raise ProviderFailed(code=failed.code) from None
            truncated = truncated or listing.truncated
            found = [(request, f) for f in listing.files]
            self._went_on(at, request, listing)
        return found, truncated

    @staticmethod
    def _went_on(at: _At, request: Request, listing: Listing) -> None:
        for gone in listing.dropped:
            if gone in request.folders:
                at.mask |= 1 << request.folders.index(gone)
        if listing.next_page is None:
            at.advance()
        else:
            at.token = listing.next_page

    async def _hits(
        self,
        actor: Actor,
        laid: Plan,
        found: Sequence[tuple[Request, RemoteFile]],
        below: Mapping[uuid.UUID, frozenset[str]],
    ) -> list[Hit]:
        named: list[tuple[uuid.UUID, RemoteFile]] = []
        for request, file in found:
            checked = below.get(request.account_id)
            owners = [
                laid.owners[(request.account_id, p)]
                for p in file.parents
                if p in request.folders
                and (request.account_id, p) in laid.owners
                and (checked is None or p in checked)
            ]
            if owners:
                named.append((min(owners), file))
        rows = await LinkRepository(self.session, actor.org_id).readable(
            actor, list({link_id for link_id, _ in named})
        )
        return [
            Hit(Listed(rows[link_id][0], rows[link_id][1]), file)
            for link_id, file in named
            if link_id in rows
        ]


async def still_below(
    laid: Plan,
    accesses: dict[uuid.UUID, GoogleAccess],
    refused: list[tuple[uuid.UUID, str]],
    found: Sequence[tuple[Request, RemoteFile]],
) -> tuple[dict[uuid.UUID, frozenset[str]], bool]:
    """Per space connection that found something, the folders holding its hits that
    still lie below their linked folder (`search_check`, review M11 R5-4); whether some
    were left unjudged. A connection refused meanwhile keeps none."""
    roots: dict[uuid.UUID, dict[str, str]] = {}
    for request, file in found:
        if request.account_id not in laid.spaces:
            continue
        for parent in file.parents:
            owner = laid.owners.get((request.account_id, parent))
            if parent in request.folders and owner is not None:
                roots.setdefault(request.account_id, {})[parent] = laid.roots[owner]
    below: dict[uuid.UUID, frozenset[str]] = {}
    unjudged = False
    for account_id, folders in roots.items():
        below[account_id] = frozenset()
        try:
            client = reaching.client(accesses[account_id])
            checked = await search_check.still_below(client, folders)
        except NotAuthorized as denied:
            refused.append((account_id, denied.code))
            unjudged = True
            continue
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
        below[account_id] = checked.below
        unjudged = unjudged or checked.unjudged
    return below, unjudged
