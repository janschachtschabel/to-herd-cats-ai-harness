"""The requests of a Drive search (plan M11 decision 9, task 5; `search.py` asks them):
the folder links she reads (`LinkRepository.readable_folders`: member spaces only,
never admin power), oldest first, at most `MAX_LINKS`; each through one connection
(`connections`, as decision 7 says): the space's when the link came through it and she
holds `drive.read` there; else her own, the one it was attached through when it is
hers, else her first active one; never another person's. Per connection its folders
(each once, in the links' order; the link's last walk, else the folder alone), packed
into requests of at most 40 folders that fit Google's query (`ids.pack`, `ids.fits`),
at most `MAX_REQUESTS` in all; more is `truncated`. The plan also says which
connections are a space's (`spaces`: their hits are checked upward live,
`search_check`, review M11 R5-4) and each link's folder (`roots`). `digest` names the
layout, so a cursor of another layout is refused."""

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.principal import PrincipalType
from app.modules.drive import ids
from app.modules.drive.link_models import DriveLink
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.repository import DriveAccountRepository

MAX_LINKS = 500
MAX_REQUESTS = 8


@dataclass(frozen=True, slots=True)
class Request:
    account_id: uuid.UUID
    folders: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Plan:
    requests: list[Request]
    owners: dict[tuple[uuid.UUID, str], uuid.UUID]  # (connection, folder) → oldest link
    roots: dict[uuid.UUID, str]  # link → its linked folder
    spaces: frozenset[uuid.UUID]  # the connections that are a space's
    truncated: bool


def digest(requests: Sequence[Request]) -> str:
    h = hashlib.sha256()
    for request in requests:
        h.update(request.account_id.bytes)
        for folder in request.folders:
            h.update(folder.encode() + b"\x00")
        h.update(b"\x01")
    return h.hexdigest()[:32]


async def plan(session: AsyncSession, actor: Actor, text: str) -> Plan:
    rows = await LinkRepository(session, actor.org_id).readable_folders(actor, MAX_LINKS + 1)
    links = rows[:MAX_LINKS]
    chosen, spaces = await connections(session, actor, links)
    return lay_out(links, chosen, spaces, text, over=len(rows) > MAX_LINKS)


class Laid(Protocol):
    """What the plan reads of a link (a row, or task 17's `agent_access.AgentLink`)."""

    @property
    def id(self) -> uuid.UUID: ...
    @property
    def file_id(self) -> str: ...
    @property
    def folder_ids(self) -> Sequence[str] | None: ...


def lay_out(
    links: Sequence[Laid],
    chosen: dict[uuid.UUID, uuid.UUID],
    spaces: frozenset[uuid.UUID],
    text: str,
    *,
    over: bool,
) -> Plan:
    """The requests for `links`, each through its `chosen` connection (task 17's agents
    choose theirs by their own rule, `agent_access.py`); `over`: links were left out."""
    folders: dict[uuid.UUID, list[str]] = {}
    owners: dict[tuple[uuid.UUID, str], uuid.UUID] = {}
    for link in links:
        account_id = chosen.get(link.id)
        if account_id is None:
            continue
        for folder in link.folder_ids or [link.file_id]:
            if (account_id, folder) not in owners:
                owners[(account_id, folder)] = link.id
                folders.setdefault(account_id, []).append(folder)
    requests = [
        Request(account_id, tuple(pack))
        for account_id, mine in folders.items()
        for pack in ids.pack(mine, lambda f: ids.fits(text, f))
    ]
    over = over or len(requests) > MAX_REQUESTS
    roots = {link.id: link.file_id for link in links}
    return Plan(requests[:MAX_REQUESTS], owners, roots, spaces, over)


async def connections(
    session: AsyncSession, actor: Actor, links: Sequence[DriveLink]
) -> tuple[dict[uuid.UUID, uuid.UUID], frozenset[uuid.UUID]]:
    """Each link's one connection (see the module's docstring), and which of those
    chosen are a space's."""
    repo = DriveAccountRepository(session, actor.org_id)
    spaces = {link.space_id for link in links if link.via_space and link.account_id}
    space_accounts: dict[uuid.UUID, DriveAccount] = {}
    for account in await repo.of_spaces(sorted(spaces), lock=False):
        if (
            account.space_id is not None
            and account.shown_state == AccountState.ACTIVE
            and await can(session, actor, Action.DRIVE_READ, account.space_id)
        ):
            space_accounts[account.space_id] = account
    mine: list[DriveAccount] = []
    if actor.principal.type == PrincipalType.USER and await can(
        session, actor, Action.DRIVE_CONNECT
    ):
        mine = sorted(await repo.personal_active(actor.principal.id), key=lambda a: a.id)
    own = {a.id for a in mine}
    chosen: dict[uuid.UUID, uuid.UUID] = {}
    for link in links:
        space = space_accounts.get(link.space_id)
        if link.via_space and space is not None and space.id == link.account_id:
            chosen[link.id] = space.id
        elif link.account_id is not None and link.account_id in own:
            chosen[link.id] = link.account_id
        elif mine:
            chosen[link.id] = mine[0].id
    via_space = frozenset(a.id for a in space_accounts.values())
    return chosen, via_space
