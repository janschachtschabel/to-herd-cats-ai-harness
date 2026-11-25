"""Limiters with a window longer than a minute (plan M10 task 5: free/busy, 60 queries in
10 minutes): their hits live in the same table, under a key of their own (`LONG`), and
outlive the minute every other counter is pruned after; nothing stays past
`LONGEST_WINDOW`."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ratelimit import (
    LONG,
    LONGEST_WINDOW,
    WINDOW,
    RateLimiter,
    RateLimitHit,
    prune_stale,
)
from app.core.retention import upkeep_after

AT = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
TEN_MINUTES = timedelta(minutes=10)


def _key() -> str:
    return f"{LONG}test:{uuid.uuid4()}"


async def test_a_limiter_counts_over_its_own_window(session: AsyncSession) -> None:
    limiter = RateLimiter(session, limit=2, window=TEN_MINUTES)
    key = _key()
    assert await limiter.admit(key, AT) is not None
    assert await limiter.admit(key, AT + timedelta(minutes=5)) is not None
    assert await limiter.admit(key, AT + timedelta(minutes=9, seconds=59)) is None
    assert await limiter.retry_after(key, AT + timedelta(minutes=9, seconds=59)) == 1
    assert await limiter.retry_after(key, AT + timedelta(minutes=6)) == 4 * 60
    assert await limiter.admit(key, AT + TEN_MINUTES + timedelta(seconds=1)) is not None


async def test_hits_of_a_long_window_outlive_the_minute_of_every_other_counter(
    session: AsyncSession,
) -> None:
    long_key, short_key = _key(), f"test:{uuid.uuid4()}"
    five_ago = AT - timedelta(minutes=5)
    session.add_all(
        [
            RateLimitHit(key=long_key, hit_at=five_ago),
            RateLimitHit(key=short_key, hit_at=five_ago),
            RateLimitHit(key=long_key, hit_at=AT - LONGEST_WINDOW - timedelta(seconds=1)),
        ]
    )
    await session.flush()
    await prune_stale(session, AT)
    left = await session.scalars(
        select(RateLimitHit.hit_at).where(RateLimitHit.key.in_([long_key, short_key]))
    )
    assert list(left) == [five_ago]


def test_a_long_window_needs_a_long_key_and_stays_within_the_longest(
    session: AsyncSession,
) -> None:
    with pytest.raises(ValueError):
        RateLimiter(session, limit=1, window=LONGEST_WINDOW + timedelta(seconds=1))
    assert RateLimiter(session, limit=1).window == WINDOW


async def test_a_long_window_refuses_a_key_the_minute_prune_would_drop(
    session: AsyncSession,
) -> None:
    with pytest.raises(ValueError):
        await RateLimiter(session, limit=1, window=TEN_MINUTES).admit("test:short", AT)


def test_the_upkeep_keeps_hits_as_long_as_the_longest_window() -> None:
    assert upkeep_after("rate_limit_hit") == LONGEST_WINDOW == TEN_MINUTES
