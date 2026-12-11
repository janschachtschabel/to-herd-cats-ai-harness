"""What an agent's run may know of and reach in Google Drive (plan M11 decisions 7 and 21,
I2, I3, I8; task 17's tools, `agents/toolbox/drive_tools.py`). Plain values in and
out: `drive` never imports `agents`.

- Which links exist for a run (`links`, `link`, `folders`): those the run's actor reads
  (`sight.readable_links_sql`: member spaces within the run's read scope, never admin
  power; a page it sees, drafts only where it sees drafts, never the trash; a ticket
  where it reads tickets; the space itself) and that agents may know of at all
  (`sight.for_agents_sql`: the space's AI policy admits the run's data location, `none`
  never; neither the link, its page nor any link of the same file is locked). Any
  other link does not exist for the run: the same answer as an unknown id.
- Through which connection (`via`): the space's, when the link was made through it,
  it is active and the run's actor holds `drive.read` there (`personal` false; the
  link's space is read by its rule); else the asking person's own, only where the run
  may use what is hers (`own_person`: alone with her or in her own automation,
  `agents/own_things.py`) and while she holds `drive.connect` (`personal` true: the
  one the link was attached through when it is hers, else her oldest active one).
  Never another person's (I2); nothing else (I3).
- `access(via)`: the connection's `GoogleAccess`, built in the transaction without a
  network call (None: not usable now)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.google_api import GoogleAccess
from app.core.principal import PrincipalType
from app.modules.ai.models import DataLocation
from app.modules.drive import reaching
from app.modules.drive.link_models import DriveLink, TargetKind
from app.modules.drive.link_repository import LinkRepository, target_sql
from app.modules.drive.models import AccountState
from app.modules.drive.repository import DriveAccountRepository
from app.modules.spaces.repository import SpaceRepository

MAX_LINKS = 500  # the most folder links one search goes through (as `search_plan`)


@dataclass(frozen=True, slots=True)
class Via:
    """The connection a run reads a link through; `personal`: the asking person's own."""

    account_id: uuid.UUID
    personal: bool


@dataclass(frozen=True, slots=True)
class AgentLink:
    """A link as a run may know it (no row: plain values)."""

    id: uuid.UUID
    space_id: uuid.UUID
    target: TargetKind
    target_id: uuid.UUID
    file_id: str
    title: str
    mime: str
    is_folder: bool
    account_id: uuid.UUID | None
    via_space: bool
    folder_ids: tuple[str, ...]


def _plain(link: DriveLink) -> AgentLink:
    if link.page_id is not None:
        target, target_id = TargetKind.PAGE, link.page_id
    elif link.ticket_id is not None:
        target, target_id = TargetKind.TICKET, link.ticket_id
    else:
        target, target_id = TargetKind.SPACE, link.space_id
    return AgentLink(
        link.id,
        link.space_id,
        target,
        target_id,
        link.file_id,
        link.title,
        link.mime,
        link.is_folder,
        link.account_id,
        link.via_space,
        tuple(link.folder_ids or ()),
    )


class AgentDrive:
    def __init__(
        self,
        session: AsyncSession,
        actor: Actor,
        location: DataLocation,
        own_person: uuid.UUID | None,
    ) -> None:
        self.session = session
        self.actor = actor
        self.location = location
        # Hers only when the run works for her alone and acts as her (I2).
        mine = actor.principal.type == PrincipalType.USER and actor.principal.id == own_person
        self.own_person = own_person if mine else None
        self._links = LinkRepository(session, actor.org_id)
        self._accounts = DriveAccountRepository(session, actor.org_id)
        self._spaces: dict[uuid.UUID, uuid.UUID | None] = {}
        self._mine: list[uuid.UUID] | None = None

    async def _seen(self, *where: ColumnElement[bool], limit: int) -> list[AgentLink]:
        rows = await self._links.agents_see(self.actor, self.location, *where, limit=limit)
        return [_plain(row) for row in rows]

    async def links(
        self, kind: TargetKind, target_id: uuid.UUID, limit: int, *, after: uuid.UUID | None
    ) -> list[AgentLink]:
        where = [target_sql(kind, target_id)]
        if after is not None:
            where.append(DriveLink.id > after)
        return await self._seen(*where, limit=limit)

    async def link(self, link_id: uuid.UUID) -> AgentLink | None:
        found = await self._seen(DriveLink.id == link_id, limit=1)
        return found[0] if found else None

    async def among(self, link_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, AgentLink]:
        if not link_ids:
            return {}
        found = await self._seen(DriveLink.id.in_(list(link_ids)), limit=len(link_ids))
        return {link.id: link for link in found}

    async def folders(self, limit: int = MAX_LINKS) -> list[AgentLink]:
        return await self._seen(DriveLink.is_folder.is_(True), limit=limit)

    async def via(self, link: AgentLink) -> Via | None:
        if link.via_space and link.account_id is not None:
            if await self._space_account(link.space_id) == link.account_id:
                return Via(link.account_id, personal=False)
        mine = await self._own()
        if not mine:
            return None
        chosen = link.account_id if link.account_id in mine else mine[0]
        return Via(chosen, personal=True)

    async def _space_account(self, space_id: uuid.UUID) -> uuid.UUID | None:
        """The space's active connection where the run reads Drive there (each space
        asked once per call)."""
        if space_id not in self._spaces:
            account = await self._accounts.of_space(space_id)
            usable = (
                account is not None
                and account.shown_state == AccountState.ACTIVE
                and await can(self.session, self.actor, Action.DRIVE_READ, space_id)
            )
            self._spaces[space_id] = account.id if usable and account is not None else None
        return self._spaces[space_id]

    async def _own(self) -> list[uuid.UUID]:
        if self._mine is None:
            self._mine = []
            if self.own_person is not None and await can(
                self.session, self.actor, Action.DRIVE_CONNECT
            ):
                rows = await self._accounts.personal_active(self.own_person)
                self._mine = [a.id for a in rows]
        return self._mine

    async def access(self, via: Via) -> GoogleAccess | None:
        account = await self._accounts.get(via.account_id)
        if account is None:
            return None
        return await reaching.access_of(self.session, account)

    async def personal_space(self) -> uuid.UUID | None:
        """The asking person's personal space (noted for what her own connection read)."""
        if self.own_person is None:
            return None
        space = await SpaceRepository(self.session).get_personal(self.actor.org_id, self.own_person)
        return space.id if space is not None else None


async def for_call(
    session: AsyncSession, actor: Actor, location: DataLocation, *, own_person: uuid.UUID | None
) -> AgentDrive:
    return AgentDrive(session, actor, location, own_person)
