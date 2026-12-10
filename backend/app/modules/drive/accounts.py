"""Drive connections (plan M11 decision 3, task 3): connect for oneself or for a team or
open space, list, rename, connect again, disconnect; the administration's overview.

- Connecting (`connect_personal`, `connect_space`): the switch held FOR SHARE and the
  person's `drive.connect` (`integrations/standing.py`), for a space `drive.moderate`
  there (a personal space: 422 `connector.space_invalid`); then, under the advisory lock
  of the owner, at most `MAX_PERSONAL` per person and `MAX_SPACE` per space (409
  `drive.account_limit`); an OAuth connector through a Drive app of the organisation
  and the connection waiting for the consent (`needs_reconnect`), whose address the
  answer carries (`Started`). The flow's end (`consent.py`) makes it active.
- By id (`_reach`): a person's connection is hers alone (anyone else's, an admin's too,
  404 `drive.account_not_found`); a space's answers 404 to whoever cannot read the
  space, and needs `drive.moderate` there to change (an admin without a membership:
  audited, `access.require`). Changing at a stale `version`: 409
  `drive.account_version_conflict`.
- "Neu verbinden" (`reconnect`) keeps the row: its connector asks a new consent (one
  taken away by a moved app is made anew through the app named), which must reach the
  same Google account (`consent.py`).
- Disconnecting needs only the right to manage the connection (a person: her own; a
  space: `drive.moderate`, review M11 R1-4), not the switch: `ending.release`.
- Lists filter with `member_space_ids`, never by admin power; the administration
  (`drive.manage`) sees every connection's owner, label and state, never content, and
  may disconnect it (audited `by_admin`), never use it.
- `usable_for`: the connections a request may read through (decision 7): first the
  space's, active, while the person holds `drive.read` there (an admin without a
  membership: audited); then her own active ones while she holds `drive.connect`;
  never another person's."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, member_space_ids, require
from app.core.errors import Conflict, Forbidden, NotFound, ValidationFailed
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.core.principal import PrincipalType
from app.modules.audit.recorder import record
from app.modules.connectors import purposes, reach
from app.modules.connectors.models import AuthKind, ConnectorScope, Purpose
from app.modules.drive import ending
from app.modules.drive.models import (
    DEFAULT_LABEL,
    MAX_PERSONAL,
    MAX_SPACE,
    AccountState,
    DriveAccount,
)
from app.modules.drive.repository import DriveAccountRepository
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.integrations.standing import Switch, may_connect
from app.modules.oauth.flow import FlowService
from app.modules.spaces.models import SpaceKind
from app.modules.spaces.repository import SpaceRepository

GOOGLE_ORIGIN = "https://www.googleapis.com"
NOT_FOUND = "drive.account_not_found"


@dataclass(frozen=True, slots=True)
class Started:
    account: DriveAccount
    authorization_url: str


def _not_found() -> NotFound:
    return NotFound(code=NOT_FOUND)


class AccountService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _repo(self, actor: Actor) -> DriveAccountRepository:
        return DriveAccountRepository(self.session, actor.org_id)

    async def _hold_switch(self, actor: Actor) -> None:
        if actor.principal.type != PrincipalType.USER:
            raise Forbidden(code="auth.permission_denied")
        found = await IntegrationSettingRepository(self.session, actor.org_id).standing_held(
            actor.principal.id, Switch.DRIVE
        )
        if found is None or not may_connect(found):
            raise Forbidden(code="auth.permission_denied")

    async def connect_personal(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        oauth_client_id: uuid.UUID,
        label: str | None = None,
    ) -> Started:
        await self._hold_switch(actor)
        repo = self._repo(actor)
        await repo.hold_owner(actor.principal.id)
        if await repo.count_personal(actor.principal.id) >= MAX_PERSONAL:
            raise Conflict(code="drive.account_limit", details={"limit": MAX_PERSONAL})
        connector = await purposes.create_personal(
            self.session,
            actor,
            purpose=Purpose.DRIVE,
            kind=AuthKind.OAUTH,
            origin=GOOGLE_ORIGIN,
            oauth_client_id=oauth_client_id,
        )
        account = await repo.add(
            DriveAccount(
                org_id=actor.org_id,
                owner_id=actor.principal.id,
                connector_id=connector.id,
                label=label or DEFAULT_LABEL,
                state=AccountState.NEEDS_RECONNECT,
            )
        )
        url = await FlowService(self.session).start(
            actor, session_id, ConnectorScope.PERSONAL, connector.id, purpose=Purpose.DRIVE
        )
        return Started(account, url)

    async def connect_space(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        space_id: uuid.UUID,
        oauth_client_id: uuid.UUID,
        label: str | None = None,
    ) -> Started:
        # The space first (unseen: 404, as for an unknown one), then `drive.connect`
        # with the switch held.
        await reach.space_repository(self.session, actor, Purpose.DRIVE, space_id, connecting=False)
        await self._hold_switch(actor)
        space = await SpaceRepository(self.session).get(actor.org_id, space_id)
        if space is None or space.kind == SpaceKind.PERSONAL:
            raise ValidationFailed(code="connector.space_invalid")
        repo = self._repo(actor)
        await repo.hold_owner(space_id)
        if await repo.count_space(space_id) >= MAX_SPACE:
            raise Conflict(code="drive.account_limit", details={"limit": MAX_SPACE})
        connector = await purposes.create_for_space(
            self.session,
            actor,
            purpose=Purpose.DRIVE,
            space_id=space_id,
            kind=AuthKind.OAUTH,
            origin=GOOGLE_ORIGIN,
            oauth_client_id=oauth_client_id,
        )
        account = await repo.add(
            DriveAccount(
                org_id=actor.org_id,
                space_id=space_id,
                connector_id=connector.id,
                label=label or DEFAULT_LABEL,
                state=AccountState.NEEDS_RECONNECT,
            )
        )
        url = await FlowService(self.session).start(
            actor, session_id, ConnectorScope.SPACE, connector.id, purpose=Purpose.DRIVE
        )
        return Started(account, url)

    async def list_mine(self, actor: Actor, params: PageParams) -> Page[DriveAccount]:
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).mine_page(
            actor.principal.id, member_space_ids(actor), after, params.limit + 1
        )
        return id_page(rows, params.limit, lambda a: a.id)

    async def of_space(self, actor: Actor, space_id: uuid.UUID) -> DriveAccount:
        await require(self.session, actor, Action.DRIVE_READ, space_id)
        found = await self._repo(actor).of_space(space_id)
        if found is None:
            raise _not_found()
        return found

    async def managed(self, actor: Actor, account_id: uuid.UUID) -> DriveAccount:
        """The connection she manages (her own; a space's with `drive.moderate` there),
        unlocked; anyone else's id 404 (task 5: browsing a whole account)."""
        found = await self._repo(actor).get(account_id)
        if found is None:
            raise _not_found()
        if found.owner_id is not None:
            if found.owner_id != actor.principal.id:
                raise _not_found()
        else:
            assert found.space_id is not None
            if not await can(self.session, actor, Action.SPACE_READ, found.space_id):
                raise _not_found()
            await require(self.session, actor, Action.DRIVE_MODERATE, found.space_id)
        return found

    async def _reach(
        self, actor: Actor, account_id: uuid.UUID, *, version: int | None = None
    ) -> DriveAccount:
        """The connection she may manage, locked; see the module's docstring."""
        repo = self._repo(actor)
        await self.managed(actor, account_id)
        locked = await repo.get(account_id, lock=True)
        if locked is None:
            raise _not_found()
        if version is not None and locked.version != version:
            raise Conflict(
                code="drive.account_version_conflict",
                details={"current_version": locked.version},
            )
        return locked

    async def rename(
        self, actor: Actor, account_id: uuid.UUID, label: str, version: int
    ) -> DriveAccount:
        account = await self._reach(actor, account_id, version=version)
        if account.label != label:
            account.label = label
            account.version += 1
            await self.session.flush()
            await record(self.session, actor, "drive.renamed", "drive_account", account.id, None)
        return account

    async def reconnect(
        self,
        actor: Actor,
        session_id: uuid.UUID | None,
        account_id: uuid.UUID,
        version: int,
        oauth_client_id: uuid.UUID | None = None,
    ) -> Started:
        await self._hold_switch(actor)
        account = await self._reach(actor, account_id, version=version)
        scope = ConnectorScope.PERSONAL if account.owner_id else ConnectorScope.SPACE
        if account.connector_id is None:
            if oauth_client_id is None:
                raise ValidationFailed(code="drive.app_required")
            if account.space_id is not None:
                made = await purposes.create_for_space(
                    self.session,
                    actor,
                    purpose=Purpose.DRIVE,
                    space_id=account.space_id,
                    kind=AuthKind.OAUTH,
                    origin=GOOGLE_ORIGIN,
                    oauth_client_id=oauth_client_id,
                )
            else:
                made = await purposes.create_personal(
                    self.session,
                    actor,
                    purpose=Purpose.DRIVE,
                    kind=AuthKind.OAUTH,
                    origin=GOOGLE_ORIGIN,
                    oauth_client_id=oauth_client_id,
                )
            account.connector_id = made.id
        account.version += 1
        await self.session.flush()
        assert account.connector_id is not None
        url = await FlowService(self.session).start(
            actor, session_id, scope, account.connector_id, purpose=Purpose.DRIVE
        )
        return Started(account, url)

    async def disconnect(self, actor: Actor, account_id: uuid.UUID, version: int) -> None:
        account = await self._reach(actor, account_id, version=version)
        await ending.release(self.session, actor, [account], "disconnected")

    async def admin_list(self, actor: Actor, params: PageParams) -> Page[DriveAccount]:
        await require(self.session, actor, Action.DRIVE_MANAGE)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).all_page(after, params.limit + 1)
        return id_page(rows, params.limit, lambda a: a.id)

    async def admin_disconnect(self, actor: Actor, account_id: uuid.UUID) -> None:
        await require(self.session, actor, Action.DRIVE_MANAGE)
        account = await self._repo(actor).get(account_id, lock=True)
        if account is None:
            raise _not_found()
        await ending.release(self.session, actor, [account], "by_admin")


async def usable_for(
    session: AsyncSession, actor: Actor, space_id: uuid.UUID | None
) -> list[DriveAccount]:
    """See the module's docstring."""
    repo = DriveAccountRepository(session, actor.org_id)
    found: list[DriveAccount] = []
    if space_id is not None:
        account = await repo.of_space(space_id)
        if (
            account is not None
            and account.shown_state == AccountState.ACTIVE
            and await can(session, actor, Action.DRIVE_READ, space_id)
        ):
            await require(session, actor, Action.DRIVE_READ, space_id)  # audits admin power
            found.append(account)
    if actor.principal.type == PrincipalType.USER and await can(
        session, actor, Action.DRIVE_CONNECT
    ):
        found += await repo.personal_active(actor.principal.id)
    return found
