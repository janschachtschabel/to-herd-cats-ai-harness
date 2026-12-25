"""A person's own connected vaults: a key is an access token.

- Making one needs `obsidian.connect` (every active person but guests while the
  organisation's switch is on), a space she belongs to (never by admin power: 404
  `space.not_found`), the second factor of a person who has one, and fewer than
  `MAX_PER_PERSON` live ones (409 `obsidian.connection_limit`). After the code is checked
  (which commits) her standing and the switch are judged again, both held FOR SHARE until
  the connection commits, so nobody ends keys without seeing this one.
- Listing and revoking work on one's own alone, also while the switch is off; anyone
  else's is 404 `obsidian.connection_not_found`. Revoking is idempotent, audited once."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.core.repository import advisory_xact_lock
from app.modules.audit.recorder import record
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.integrations.standing import Switch, may_connect
from app.modules.obsidian.models import MAX_PER_PERSON, ObsidianConnection
from app.modules.obsidian.repository import ConnectionRepository
from app.modules.spaces.models import Space
from app.modules.totp.gate import require_second_factor

TARGET = "obsidian_connection"
PREFIX = "herd_obs_"
RANDOM_BYTES = 32  # 256 bits


def key_digest(key: str) -> bytes:
    """SHA-256 of the clear text (any text: a malformed one simply never matches)."""
    return hashlib.sha256(key.encode("utf-8", "surrogatepass")).digest()


@dataclass(frozen=True, slots=True)
class Listed:
    connection: ObsidianConnection
    space_name: str


@dataclass(frozen=True, slots=True)
class Created(Listed):
    key: str  # the clear text, this once


class ConnectionService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session, self.clock = session, clock
        self.repo = ConnectionRepository(session)

    async def create(
        self, actor: Actor, space_id: uuid.UUID, name: str, *, code: str | None
    ) -> Created:
        await require(self.session, actor, Action.OBSIDIAN_CONNECT)
        await self._space(actor, space_id)
        await self._below_limit(actor)  # before the code: a refusal spends none
        await require_second_factor(self.session, actor, code)  # commits its count
        await advisory_xact_lock(self.session, f"obsidian-connections:{actor.principal.id}")
        settings = IntegrationSettingRepository(self.session, actor.org_id)
        standing = await settings.standing_held(actor.principal.id, Switch.OBSIDIAN)
        if standing is None or not may_connect(standing):
            raise Forbidden(code="auth.permission_denied")
        space = await self._space(actor, space_id)
        await self._below_limit(actor)
        key = PREFIX + secrets.token_urlsafe(RANDOM_BYTES)
        connection = await self.repo.add(
            ObsidianConnection(
                org_id=actor.org_id,
                user_id=actor.principal.id,
                space_id=space.id,
                name=name,
                token_hash=key_digest(key),
                created_at=self.clock.now(),
            )
        )
        details = {"space_id": str(space.id)}
        await record(
            self.session, actor, "obsidian_connection.created", TARGET, connection.id, details
        )
        return Created(connection, space.name, key)

    async def list(self, actor: Actor, params: PageParams) -> Page[Listed]:
        """One's own, newest first (ended ones too, for a month)."""
        before = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.repo.own_page(actor.org_id, actor.principal.id, before, params.limit + 1)
        return id_page([Listed(*row) for row in rows], params.limit, lambda r: r.connection.id)

    async def revoke(self, actor: Actor, connection_id: uuid.UUID) -> None:
        connection = await self.repo.own(actor.org_id, actor.principal.id, connection_id)
        if connection is None:
            raise NotFound(code="obsidian.connection_not_found")
        if await self.repo.revoke(actor.org_id, connection.id, self.clock.now()):
            await record(self.session, actor, "obsidian_connection.revoked", TARGET, connection.id)

    async def _space(self, actor: Actor, space_id: uuid.UUID) -> Space:
        space = await self.repo.space(actor, space_id)
        if space is None:
            raise NotFound(code="space.not_found")
        return space

    async def _below_limit(self, actor: Actor) -> None:
        if await self.repo.count_live(actor.org_id, actor.principal.id) >= MAX_PER_PERSON:
            raise Conflict(code="obsidian.connection_limit")
