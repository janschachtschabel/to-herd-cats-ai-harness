"""How often a person's requests may ask a calendar provider (plan M10 task 13c, review
R13c-4; task 15, R15-8): `REMOTE_LIMIT` (30) per person in `REMOTE_WINDOW` (10
minutes), counted by `RateLimiter` under `long:calendar-remote:<principal>` at the wall
time. Every request that asks counts: the remote calendars, `link`, a mode change to
`two_way` (`links.py`), CalDAV discovery and connecting (`accounts.py`). A refusal is
429 `calendar_sync.remote_limited` with `Retry-After`; it asks nothing and counts
nothing. Disconnecting deletes the account's copies first only when the limit admits
it (`admit`, `disconnecting.py`), and goes on without asking otherwise."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.clock import Clock, WallClock
from app.core.errors import RateLimited
from app.core.ratelimit import LONG, RateLimiter

REMOTE_LIMIT = 30
REMOTE_WINDOW = timedelta(minutes=10)
REMOTE_LIMITED = "calendar_sync.remote_limited"
LIMIT_CLOCK: Clock = WallClock()  # rate limits go by the wall time


def _key(actor: Actor) -> str:
    return f"{LONG}calendar-remote:{actor.principal}"


async def admit(session: AsyncSession, actor: Actor) -> bool:
    """One ask counted when the limit admits it (disconnecting asks only then: a
    refusal there skips the ask, never the request, task 16)."""
    limiter = RateLimiter(session, limit=REMOTE_LIMIT, window=REMOTE_WINDOW)
    return await limiter.admit(_key(actor), LIMIT_CLOCK.now()) is not None


async def count(session: AsyncSession, actor: Actor) -> None:
    """One request that asks a provider, within `REMOTE_LIMIT` (else `RateLimited`)."""
    limiter = RateLimiter(session, limit=REMOTE_LIMIT, window=REMOTE_WINDOW)
    key = _key(actor)
    now = LIMIT_CLOCK.now()
    if await limiter.admit(key, now) is not None:
        return
    refused = RateLimited(code=REMOTE_LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused
