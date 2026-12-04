"""A feed's fetch to the actor it reads as (plan M10 decision 11, I16): HTTP Basic, the
feed's token as the password (any user name), outside the session and CSRF.

- One path for every caller: the attempt is reserved with the failure limits of the
  feed's id and the caller's address, and of the address alone (`FailureLimiter`, the
  login's limit per minute each: a guesser locks the feed, and then every feed, for
  her address alone, also when she varies the id; module review M10a); the feed is
  looked up by its id in one statement with its person's standing and the organisation's switch; the
  password's SHA-256 is compared in constant time with the stored hash (with a dummy
  for an unknown id); then one decision. A wrong or missing token, an unknown or
  malformed id, a revoked feed, a deactivated person or a guest, the switch off and a
  locked feed all raise `FeedDenied`, which the route answers with the same 401
  (`WWW-Authenticate: Basic`, no body); every refusal but the lock runs the same
  statements (`tests/test_calendar_feed_fetch.py`). `denied` and `throttled` count
  their answer in `herd_calendar_feed_requests_total` (a counter, no statement).
- Nothing of the person's rights is kept in the feed: the actor is built from the
  person as she is now (role, groups); what the feed shows follows the lists' rule
  (`feed_serving.py`).
- A fetch whose token matched counts against `FETCH_LIMIT` per feed in
  `FETCH_WINDOW` (`core/ratelimit.RateLimiter`, key `long:calendar-feed:<id>`, judged
  at the wall time `LIMIT_CLOCK`; review R8a-3): beyond it `FeedThrottled`, which the
  route answers 429 with `Retry-After` and no body. A calendar client polls every few
  minutes, so the limit never bites one (a handful of devices on one feed neither); it
  bounds a token that is fetched in a loop. Judged only after the token matched, so it
  tells a guesser nothing and leaves the refusals' sameness alone.
- `last_used_at` is set to the minute of the fetch, at most once a minute.

The clear text never leaves this module's arguments: it is not logged, stored or put
into an error.
"""

import base64
import binascii
import hmac
import uuid
from dataclasses import dataclass
from datetime import timedelta

from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import SYSTEM_CLOCK, Clock, WallClock
from app.core.config import get_settings
from app.core.failure_limit import FailureLimiter
from app.core.principal import Principal
from app.core.ratelimit import LONG, RateLimiter, limit_key
from app.modules.calendars.feed_models import DIGEST_BYTES, CalendarFeed
from app.modules.calendars.feed_repository import FeedRepository, Looked
from app.modules.calendars.feeds import feed_digest
from app.modules.calendars.metrics import FEED_REQUESTS
from app.modules.calendars.standing import may_feed
from app.modules.groups.repository import GroupRepository

BASIC = "basic "
CHALLENGE = 'Basic realm="calendar", charset="UTF-8"'
_NO_FEED = uuid.UUID(int=0)
_NO_HASH = bytes(DIGEST_BYTES)
FETCH_LIMIT = 30
FETCH_WINDOW = timedelta(minutes=10)
# The time the fetch limit counts by: the wall time, like every rate limit (tests set
# a `SettableClock`).
LIMIT_CLOCK: Clock = WallClock()


class FeedDenied(Exception):
    """Any refusal of a fetch; never says which."""


class FeedThrottled(Exception):
    """A right token fetched more than `FETCH_LIMIT` times in `FETCH_WINDOW`."""

    def __init__(self, retry_after: int) -> None:
        super().__init__("calendar feed throttled")
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class Resolved:
    actor: Actor
    feed: CalendarFeed


def denied() -> Response:
    """The one answer to every refused fetch: 401, the challenge, no body (counted)."""
    FEED_REQUESTS.labels(outcome="denied").inc()
    return Response(status_code=401, headers={"WWW-Authenticate": CHALLENGE})


def throttled(refused: FeedThrottled) -> Response:
    """429, when to come back, no body (counted)."""
    FEED_REQUESTS.labels(outcome="limited").inc()
    return Response(status_code=429, headers={"Retry-After": str(refused.retry_after)})


def password_of(authorization: str | None) -> str:
    """The password of a Basic header ("" for none, another scheme or a malformed one)."""
    if authorization is None or authorization[: len(BASIC)].lower() != BASIC:
        return ""
    try:
        pair = base64.b64decode(authorization[len(BASIC) :].strip(), validate=True)
        text = pair.decode("utf-8")
    except (binascii.Error, ValueError):
        return ""
    return text.partition(":")[2]


def feed_id_of(text: str) -> uuid.UUID:
    """The feed id of the path (a malformed one is an id no feed has)."""
    try:
        return uuid.UUID(text)
    except ValueError:
        return _NO_FEED


async def resolve(
    session: AsyncSession,
    feed_id: uuid.UUID,
    password: str,
    address: str | None,
    *,
    clock: Clock = SYSTEM_CLOCK,
) -> Resolved:
    limiters = _limiters(session, feed_id, address)
    attempts = await _begin(session, limiters)  # commits
    looked = await FeedRepository(session).lookup(feed_id)
    stored = looked.feed.token_hash if looked is not None else _NO_HASH
    matches = hmac.compare_digest(stored, feed_digest(password))
    if looked is None or not (matches and _usable(looked)):
        for limiter, attempt in zip(limiters, attempts, strict=True):
            await limiter.fail(attempt)  # commits
        raise FeedDenied()
    for limiter, attempt in zip(limiters, attempts, strict=True):
        await limiter.end(attempt)
    feed = looked.feed
    await _count_fetch(session, feed.id)
    now = clock.now()
    await FeedRepository(session).touch(feed.org_id, feed.id, now.replace(second=0, microsecond=0))
    principal = Principal.user(feed.user_id)
    groups = await GroupRepository(session).group_ids_for(principal)
    return Resolved(Actor(feed.org_id, principal, looked.system_role, groups), feed)


def _limiters(
    session: AsyncSession, feed_id: uuid.UUID, address: str | None
) -> tuple[FailureLimiter, FailureLimiter]:
    """Wrong tokens count per feed and address (the sign-in's per-account number) and
    per address alone (its per-address number, re-check RC-M10a-2: a guesser who
    varies the id is held, while stale fetches of others behind the same address do
    not lock its right tokens out), as the sign-in counts an account and an address."""
    settings, key = get_settings(), limit_key(address)
    return (
        FailureLimiter(
            session,
            f"calendar-feed-fail-addr:{key}",
            limit=settings.login_ip_rate_limit_per_minute,
        ),
        FailureLimiter(
            session,
            f"calendar-feed-fail:{feed_id}:{key}",
            limit=settings.login_rate_limit_per_minute,
        ),
    )


async def _begin(session: AsyncSession, limiters: tuple[FailureLimiter, ...]) -> list[uuid.UUID]:
    """A reservation of each limiter, else `FeedDenied` (the ones made are dropped)."""
    attempts: list[uuid.UUID] = []
    for limiter in limiters:
        attempt = await limiter.begin()  # commits
        if attempt is None:
            for made, held in zip(limiters, attempts, strict=False):
                await made.end(held)
            await session.commit()
            raise FeedDenied()
        attempts.append(attempt)
    return attempts


async def _count_fetch(session: AsyncSession, feed_id: uuid.UUID) -> None:
    """One more fetch of the feed, else `FeedThrottled`; commits (as the failure
    count)."""
    limiter = RateLimiter(session, limit=FETCH_LIMIT, window=FETCH_WINDOW)
    key = f"{LONG}calendar-feed:{feed_id}"
    now = LIMIT_CLOCK.now()
    if await limiter.acquire(key, now) is None:
        raise FeedThrottled(await limiter.retry_after(key, now))


def _usable(looked: Looked) -> bool:
    return looked.feed.revoked_at is None and may_feed(
        looked.is_active, looked.system_role, looked.feeds_enabled
    )
