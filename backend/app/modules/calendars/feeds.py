"""A person's own calendar feeds (plan M10 decision 11, I16): a feed token is an access
token.

- Making one needs `calendar.feed` (every active person but guests while the
  organisation's feeds switch is on; else 403), a calendar the person lists (the lists'
  rule, never admin power: else 404 `calendar.not_found`, as for an unknown id; none
  for "Meine Termine"), the second factor of a person who has one (`totp/gate.py`, as
  for an access token), and fewer than `MAX_FEEDS_PER_PERSON` feeds not revoked (409
  `calendar.feed_limit`; counted under a lock per person). A busy-only feed needs
  `HERD_SECRET_KEY` (its busy blocks are written under opaque UIDs: 503
  `calendar.secret_key_missing`). The token's clear text is returned this once; the
  row keeps its SHA-256.
- Listing and revoking work on one's own feeds alone (someone else's answers 404
  `calendar.feed_not_found`, as an unknown id), also while the switch is off, so a
  person can always end what she made. Revoking is idempotent and audited once.
- The audit names the calendar and whether busy-only, never a hash or clear text.
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, member_space_ids, require
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.core.repository import advisory_xact_lock
from app.modules.audit.recorder import record
from app.modules.calendars.exporting import SecretKeyMissing
from app.modules.calendars.feed_models import MAX_FEEDS_PER_PERSON, CalendarFeed
from app.modules.calendars.feed_repository import FeedRepository
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.service import calendar_not_found
from app.modules.totp.gate import require_second_factor

TARGET = "calendar_feed"
PREFIX = "herd_cal_"
RANDOM_BYTES = 32  # 256 bits


def new_secret() -> str:
    return PREFIX + secrets.token_urlsafe(RANDOM_BYTES)


def feed_digest(secret: str) -> bytes:
    """SHA-256 of the clear text (any text: a malformed one simply never matches)."""
    return hashlib.sha256(secret.encode("utf-8", "surrogatepass")).digest()


def feed_not_found() -> NotFound:
    return NotFound(code="calendar.feed_not_found")


@dataclass(frozen=True, slots=True)
class NewFeed:
    calendar_id: uuid.UUID | None = None  # None: "Meine Termine"
    busy_only: bool = False


@dataclass(frozen=True, slots=True)
class Created:
    feed: CalendarFeed
    token: str  # the clear text, this once


class FeedService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock
        self.repo = FeedRepository(session)

    async def create(self, actor: Actor, data: NewFeed, *, code: str | None) -> Created:
        await require(self.session, actor, Action.CALENDAR_FEED)
        if data.calendar_id is not None:
            calendars = CalendarRepository(self.session, actor.org_id)
            if await calendars.find(data.calendar_id, member_space_ids(actor)) is None:
                raise calendar_not_found()
        if data.busy_only and get_settings().secret_key is None:
            raise SecretKeyMissing()
        await self._below_limit(actor)  # before the code: a refusal spends none
        await require_second_factor(self.session, actor, code)  # commits its count
        await advisory_xact_lock(self.session, f"calendar-feeds:{actor.principal.id}")
        await self._below_limit(actor)
        secret = new_secret()
        feed = await self.repo.add(
            CalendarFeed(
                org_id=actor.org_id,
                user_id=actor.principal.id,
                calendar_id=data.calendar_id,
                busy_only=data.busy_only,
                token_hash=feed_digest(secret),
                created_at=self.clock.now(),
            )
        )
        details = {
            "calendar_id": str(data.calendar_id) if data.calendar_id else None,
            "busy_only": data.busy_only,
        }
        await record(self.session, actor, "calendar_feed.created", TARGET, feed.id, details)
        return Created(feed, secret)

    async def list(self, actor: Actor, params: PageParams) -> Page[CalendarFeed]:
        """The actor's own feeds, newest first (revoked ones too, for a month)."""
        before = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.repo.own_page(actor.org_id, actor.principal.id, before, params.limit + 1)
        return id_page(rows, params.limit, lambda f: f.id)

    async def revoke(self, actor: Actor, feed_id: uuid.UUID) -> None:
        feed = await self.repo.own(actor.org_id, actor.principal.id, feed_id)
        if feed is None:
            raise feed_not_found()
        if await self.repo.revoke(actor.org_id, feed.id, self.clock.now()):
            await record(self.session, actor, "calendar_feed.revoked", TARGET, feed.id)

    async def _below_limit(self, actor: Actor) -> None:
        if await self.repo.count_live(actor.org_id, actor.principal.id) >= MAX_FEEDS_PER_PERSON:
            raise Conflict(code="calendar.feed_limit")
