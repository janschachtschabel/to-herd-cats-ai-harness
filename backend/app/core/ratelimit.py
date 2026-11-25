"""Sliding-window rate limiter backed by PostgreSQL.

Every API replica shares the same counters, so limits hold in a cluster. It is not
tenant data (a login attempt has no organisation yet), so the table has no org_id.

- Atomic per key: a transaction-level advisory lock on the key serialises count and
  insert, so concurrent attempts cannot all pass the count before any of them is
  recorded.
- A limiter counts over its window: `WINDOW` (a minute), or a longer one up to
  `LONGEST_WINDOW` (10 minutes; free/busy, plan M10 task 5) for keys that start with
  `LONG`. Each check also deletes up to `PRUNE_BATCH` rows of any key that no window
  counts any more (older than a minute, `LONG` keys older than `LONGEST_WINDOW`), so
  keys that are never used again do not stay (index on `hit_at`).
- A hit can be released again (`release`). Limits on failures only, which must not
  count attempts in flight, use `failure_limit.FailureLimiter` (same table).
- Limits per client address use `limit_key`: an IPv4 address as it is, an IPv6 address
  by its /64 (one host normally controls a whole /64). The audit log keeps the full
  address.
"""

import ipaddress
import math
import uuid
from datetime import datetime, timedelta

from sqlalchemy import DateTime, String, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, UuidPk, utcnow
from app.core.repository import advisory_xact_lock, locked_batch

WINDOW = timedelta(seconds=60)
LONGEST_WINDOW = timedelta(minutes=10)
LONG = "long:"  # the prefix of every key a window longer than `WINDOW` counts
PRUNE_BATCH = 500


def limit_key(address: str | None) -> str:
    """The part of a client address a per-address limit counts by."""
    if address is None:
        return "unknown"
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return str(ip.ipv4_mapped)
        return str(ipaddress.IPv6Network((ip, 64), strict=False))
    return str(ip)


class RateLimitHit(UuidPk, Base):
    __tablename__ = "rate_limit_hit"

    key: Mapped[str] = mapped_column(String(320), index=True, nullable=False)
    hit_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)


class RateLimiter:
    def __init__(self, session: AsyncSession, *, limit: int, window: timedelta = WINDOW) -> None:
        if not timedelta(0) < window <= LONGEST_WINDOW:
            raise ValueError("a limiter's window lies within LONGEST_WINDOW")
        self.session = session
        self.limit = limit
        self.window = window

    async def acquire(self, key: str, now: datetime | None = None) -> uuid.UUID | None:
        """Record a hit for `key` if it is within the limit: its id, else None.

        Commits at once: the hit must survive even if the request then fails (a
        rejected login is exactly what is counted), and the commit ends the lock."""
        hit = await self.admit(key, now)
        await self.session.commit()
        return hit

    async def admit(self, key: str, now: datetime | None = None) -> uuid.UUID | None:
        """`acquire` inside the caller's transaction: the hit stands or falls with it,
        and the key's lock is held until it ends (keep that transaction short)."""
        if self.window > WINDOW and not key.startswith(LONG):
            raise ValueError(f"a window longer than a minute counts keys that start with {LONG}")
        now = now or utcnow()
        cutoff = now - self.window
        await advisory_xact_lock(self.session, f"ratelimit:{key}")
        await prune_stale(self.session, now)
        count_stmt = (
            select(func.count())
            .select_from(RateLimitHit)
            .where(RateLimitHit.key == key, RateLimitHit.hit_at >= cutoff)
        )
        hits = int(await self.session.scalar(count_stmt) or 0)
        if hits >= self.limit:
            return None
        hit = RateLimitHit(key=key, hit_at=now)
        self.session.add(hit)
        await self.session.flush()
        return hit.id

    async def retry_after(self, key: str, now: datetime | None = None) -> int:
        """Whole seconds until the oldest hit of `key` in the window leaves it (at
        least 1): when the next attempt may pass."""
        now = now or utcnow()
        oldest = await self.session.scalar(
            select(func.min(RateLimitHit.hit_at)).where(
                RateLimitHit.key == key, RateLimitHit.hit_at >= now - self.window
            )
        )
        if oldest is None:
            return 1
        return max(1, math.ceil((oldest + self.window - now).total_seconds()))

    async def release(self, hit_id: uuid.UUID) -> None:
        """Take a hit back (it did not count); part of the caller's transaction."""
        await self.session.execute(delete(RateLimitHit).where(RateLimitHit.id == hit_id))


async def prune_stale(session: AsyncSession, now: datetime) -> None:
    """Delete up to `PRUNE_BATCH` rows no window counts at `now`, of any key: older than
    `WINDOW`, and for `LONG` keys older than `LONGEST_WINDOW`; rows another transaction
    is pruning are skipped."""
    stale = locked_batch(
        select(RateLimitHit.id)
        .where(
            RateLimitHit.hit_at < now - WINDOW,
            or_(
                RateLimitHit.hit_at < now - LONGEST_WINDOW,
                RateLimitHit.key.not_like(f"{LONG}%"),
            ),
        )
        .limit(PRUNE_BATCH)
        .with_for_update(skip_locked=True),
        "stale",
    )
    await session.execute(delete(RateLimitHit).where(RateLimitHit.id == stale.c.id))
