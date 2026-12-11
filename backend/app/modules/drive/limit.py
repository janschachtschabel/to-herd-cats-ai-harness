"""How often a person may open Drive at Google (plan M11 decision 7, tasks 4 and 5):
`LIMIT` (60) requests per person in `WINDOW` (10 minutes), counted by `RateLimiter`
under `long:drive:<principal>` at the wall time: a link's details now, browsing and
searching (task 5) with them. A refusal is 429 `drive.limited` with `Retry-After`; it
asks nothing and counts nothing."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.clock import Clock, WallClock
from app.core.errors import RateLimited
from app.core.ratelimit import LONG, RateLimiter

LIMIT = 60
WINDOW = timedelta(minutes=10)
LIMITED = "drive.limited"
LIMIT_CLOCK: Clock = WallClock()


async def count(session: AsyncSession, actor: Actor) -> None:
    """One request that opens Drive, inside the caller's transaction (else
    `RateLimited`)."""
    limiter = RateLimiter(session, limit=LIMIT, window=WINDOW)
    key = f"{LONG}drive:{actor.principal}"
    now = LIMIT_CLOCK.now()
    if await limiter.admit(key, now) is not None:
        return
    refused = RateLimited(code=LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused
