"""A feed's fetch to the actor it reads as (plan M10 decision 11, I16): HTTP Basic, the
feed's token as the password (any user name), outside the session and CSRF.

- One path for every caller: the attempt is reserved with the failure limit of the
  feed's id and the caller's address (`FailureLimiter`, the login's limit per minute:
  a guesser locks the feed for her address alone); the feed is looked up by its id in
  one statement with its person's standing and the organisation's switch; the
  password's SHA-256 is compared in constant time with the stored hash (with a dummy
  for an unknown id); then one decision. A wrong or missing token, an unknown or
  malformed id, a revoked feed, a deactivated person or a guest, the switch off and a
  locked feed all raise `FeedDenied`, which the route answers with the same 401
  (`WWW-Authenticate: Basic`, no body); every refusal but the lock runs the same
  statements (`tests/test_calendar_feed_fetch.py`).
- Nothing of the person's rights is kept in the feed: the actor is built from the
  person as she is now (role, groups); what the feed shows follows the lists' rule
  (`feed_serving.py`).
- `last_used_at` is set to the minute of the fetch, at most once a minute.

The clear text never leaves this module's arguments: it is not logged, stored or put
into an error.
"""

import base64
import binascii
import hmac
import uuid
from dataclasses import dataclass

from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.failure_limit import FailureLimiter
from app.core.principal import Principal
from app.core.ratelimit import limit_key
from app.modules.calendars.feed_models import DIGEST_BYTES, CalendarFeed
from app.modules.calendars.feed_repository import FeedRepository, Looked
from app.modules.calendars.feeds import feed_digest
from app.modules.calendars.standing import may_feed
from app.modules.groups.repository import GroupRepository

BASIC = "basic "
CHALLENGE = 'Basic realm="calendar", charset="UTF-8"'
_NO_FEED = uuid.UUID(int=0)
_NO_HASH = bytes(DIGEST_BYTES)


class FeedDenied(Exception):
    """Any refusal of a fetch; never says which."""


@dataclass(frozen=True, slots=True)
class Resolved:
    actor: Actor
    feed: CalendarFeed


def denied() -> Response:
    """The one answer to every refused fetch: 401, the challenge, no body."""
    return Response(status_code=401, headers={"WWW-Authenticate": CHALLENGE})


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
    limiter = FailureLimiter(
        session,
        f"calendar-feed-fail:{feed_id}:{limit_key(address)}",
        limit=get_settings().login_rate_limit_per_minute,
    )
    attempt = await limiter.begin()  # commits
    if attempt is None:
        raise FeedDenied()
    looked = await FeedRepository(session).lookup(feed_id)
    stored = looked.feed.token_hash if looked is not None else _NO_HASH
    matches = hmac.compare_digest(stored, feed_digest(password))
    if looked is None or not (matches and _usable(looked)):
        await limiter.fail(attempt)  # commits
        raise FeedDenied()
    await limiter.end(attempt)
    feed = looked.feed
    now = clock.now()
    await FeedRepository(session).touch(feed.org_id, feed.id, now.replace(second=0, microsecond=0))
    principal = Principal.user(feed.user_id)
    groups = await GroupRepository(session).group_ids_for(principal)
    return Resolved(Actor(feed.org_id, principal, looked.system_role, groups), feed)


def _usable(looked: Looked) -> bool:
    return looked.feed.revoked_at is None and may_feed(
        looked.is_active, looked.system_role, looked.feeds_enabled
    )
