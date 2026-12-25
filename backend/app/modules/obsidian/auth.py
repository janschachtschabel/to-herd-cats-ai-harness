"""A vault's key to the actor it acts with.

- `Authorization: Bearer herd_obs_…` is hashed and looked up once. An unknown or ended
  key, one of an inactive person or a guest, and every key while the organisation's
  switch is off answer the same 401 `obsidian.key_invalid`.
- The key keeps no rights: each call acts as its person is now (role, groups), held to
  the connection's one space for reading and writing. A space she no longer belongs to is
  403 `obsidian.space_closed`, also for an admin: the plugin must be able to tell "not
  yours any more" from "nothing there", which it would delete.
- Wrong keys count per address (the sign-in's number), calls per key
  (`CALLS_PER_MINUTE`, in place of the write limit of people: the first sync of a vault
  is thousands of writes); beyond either 429 `obsidian.limited` with `Retry-After`.

The clear text never leaves this module's arguments."""

import hmac
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor, ReadScope, WriteScope
from app.core.clock import SYSTEM_CLOCK, Clock, WallClock
from app.core.config import get_settings
from app.core.errors import Forbidden, RateLimited, Unauthorized
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.core.ratelimit import RateLimiter, limit_key
from app.modules.groups.repository import GroupRepository
from app.modules.integrations.standing import may_connect
from app.modules.obsidian.connections import key_digest
from app.modules.obsidian.models import ObsidianConnection
from app.modules.obsidian.repository import ConnectionRepository, Looked
from app.modules.spaces.models import Space

BEARER = "bearer "
CALLS_PER_MINUTE = 600
LIMIT_CLOCK: Clock = WallClock()


@dataclass(frozen=True, slots=True)
class Resolved:
    actor: Actor
    connection: ObsidianConnection
    space: Space


async def resolve(
    session: AsyncSession,
    authorization: str | None,
    address: str | None,
    *,
    clock: Clock = SYSTEM_CLOCK,
) -> Resolved:
    repo = ConnectionRepository(session)
    digest = key_digest(_bearer(authorization))
    looked = await repo.lookup(digest)
    if looked is None or not _usable(looked, digest):
        limit = get_settings().login_ip_rate_limit_per_minute
        await _count(session, f"obsidian-key-fail:{limit_key(address)}", limit)
        raise Unauthorized(code="obsidian.key_invalid")
    connection = looked.connection
    minute = clock.now().replace(second=0, microsecond=0)
    await repo.touch(connection.org_id, connection.id, minute)
    await _count(session, f"obsidian:{connection.id}", CALLS_PER_MINUTE)  # commits
    principal = Principal.user(connection.user_id)
    actor = Actor(
        connection.org_id,
        principal,
        looked.standing.system_role,
        await GroupRepository(session).group_ids_for(principal),
        ReadScope.of({connection.space_id: SpaceRole.ADMIN}, drafts=True),
        WriteScope.of([connection.space_id]),
    )
    space = await repo.space(actor, connection.space_id)
    if space is None:
        raise Forbidden(code="obsidian.space_closed")
    return Resolved(actor, connection, space)


async def _count(session: AsyncSession, key: str, limit: int) -> None:
    limiter, now = RateLimiter(session, limit=limit), LIMIT_CLOCK.now()
    if await limiter.acquire(key, now) is None:
        refused = RateLimited(code="obsidian.limited")
        refused.retry_after = await limiter.retry_after(key, now)
        raise refused


def _bearer(authorization: str | None) -> str:
    if authorization is None or authorization[: len(BEARER)].lower() != BEARER:
        return ""
    return authorization[len(BEARER) :].strip()


def _usable(looked: Looked, digest: bytes) -> bool:
    return (
        hmac.compare_digest(looked.connection.token_hash, digest)
        and looked.connection.revoked_at is None
        and may_connect(looked.standing)
    )
