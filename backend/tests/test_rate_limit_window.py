"""Limiters with a window longer than a minute (plan M10 task 5: free/busy, 60 queries in
10 minutes): their hits live in the same table, under a key of their own (`LONG`), and
outlive the minute every other counter is pruned after; nothing stays past
`LONGEST_WINDOW`."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ratelimit
from app.core.ratelimit import (
    LONG,
    LONGEST_WINDOW,
    WINDOW,
    RateLimiter,
    RateLimitHit,
    prune_stale,
    stale_batches,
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


async def _generic_plan(session: AsyncSession, statement: Delete) -> str:
    """The plan PostgreSQL keeps for `statement` once it plans it generically (asyncpg
    prepares every statement; after five runs a generic plan knows no parameter)."""
    compiled = statement.compile(dialect=session.get_bind().dialect)
    values = []
    for name in compiled.positiontup or ():
        value = compiled.params[name]
        values.append(f"'{value.isoformat()}'" if isinstance(value, datetime) else repr(value))
    name = f"prune_{uuid.uuid4().hex}"
    await session.execute(text("SET LOCAL plan_cache_mode = force_generic_plan"))
    await session.execute(text("SET LOCAL enable_seqscan = off"))
    await session.execute(text(f"PREPARE {name} AS {compiled}"))
    try:
        found = await session.execute(text(f"EXPLAIN EXECUTE {name}({', '.join(values)})"))
        return "\n".join(row[0] for row in found)
    finally:
        await session.execute(text(f"DEALLOCATE {name}"))


async def test_the_minute_prune_never_walks_the_hits_of_a_long_window(
    session: AsyncSession,
) -> None:
    """Review R5-5: the prune runs at every check of every limiter. Hits of a long
    window between a minute and ten minutes old are no stale rows, so the minute's
    batch reads a partial index that holds no `LONG` key (even in a generic plan),
    and the batch of every key reads the rows older than the longest window alone."""
    any_key, short_keys = stale_batches(AT)
    assert "ix_rate_limit_hit_short_hit_at" in await _generic_plan(session, short_keys)
    assert "ix_rate_limit_hit_hit_at" in await _generic_plan(session, any_key)


async def test_both_statements_of_a_prune_share_one_batch(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The second statement deletes what the first left of `PRUNE_BATCH`: a batch of 2
    takes the long hit past ten minutes and one of the two short hits past a minute,
    never the long hit of five minutes."""
    monkeypatch.setattr(ratelimit, "PRUNE_BATCH", 2)
    long_key, short_key = _key(), f"test:{uuid.uuid4()}"
    five_ago = AT - timedelta(minutes=5)
    session.add_all(
        [
            RateLimitHit(key=long_key, hit_at=AT - LONGEST_WINDOW - timedelta(seconds=1)),
            RateLimitHit(key=long_key, hit_at=five_ago),
            RateLimitHit(key=short_key, hit_at=AT - timedelta(minutes=2)),
            RateLimitHit(key=short_key, hit_at=AT - timedelta(minutes=3)),
        ]
    )
    await session.flush()
    await prune_stale(session, AT)
    left = await session.execute(
        select(RateLimitHit.key, RateLimitHit.hit_at).where(
            RateLimitHit.key.in_([long_key, short_key])
        )
    )
    rows = sorted((key, at) for key, at in left)
    assert [row[0] for row in rows] == sorted([long_key, short_key])
    assert (long_key, five_ago) in rows
