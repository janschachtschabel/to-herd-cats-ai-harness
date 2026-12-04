"""Calendar subscriptions (plan M10 decision 11, task 8b): a calendar of a space filled
from an `.ics` address by the worker (`worker/calendar_fetch.py`).

- Everything needs `calendar.moderate` in the space (an admin outside it passes
  `access.require`, audited); a subscription the caller may not reach, one whose
  calendar is archived and an unknown id answer 404 `subscription.not_found`.
- `create` makes the calendar (kind `subscription`, counted toward the space's 20) and
  the subscription, due at once. The address is checked (`subscription_urls.normalise`:
  `webcal://` → `https://`, https only, no user part, no private address unless the
  operator allows it) and stored `enc:` (422 `secrets.key_missing` without
  `HERD_SECRET_KEY`); only its host is ever shown.
- `update` names the version read (409 `subscription.version_conflict`): a new address
  (fetched anew at once, the ETag and failures forgotten) and/or pausing or resuming
  (resuming forgets the failures and makes it due at once). `fetch_now` makes it due
  at once (and resumes it). Each of these lets a worker's lease go (review M10c-B-1).
  `remove` deletes the subscription and archives its calendar (gone for everyone, its
  events deleted, like any archived calendar's, review M10c-C-2); archiving
  the calendar itself (`CalendarService.archive`) ends its subscription the same way.
- Audited with ids only (never the address): `calendar.subscribed`,
  `calendar.subscription_changed` (the fields' names), `calendar.unsubscribed`.
Services never commit: the caller owns the transaction.
"""

import builtins
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination, secrets
from app.core.access import Action, Actor, require, visible_space_ids
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.calendars.archiving import archive_calendar
from app.modules.calendars.models import DEFAULT_TIME_ZONE, CalendarColor, CalendarKind
from app.modules.calendars.service import CalendarService, NewCalendar
from app.modules.calendars.subscription_audit import audit_subscription
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.subscription_repository import SubscriptionRepository
from app.modules.calendars.subscription_urls import host_of, normalise


@dataclass(frozen=True, slots=True)
class NewSubscription:
    url: str
    name: str
    color: CalendarColor = CalendarColor.BLUE
    time_zone: str = DEFAULT_TIME_ZONE


def _stored(subscription: CalendarSubscription) -> str | None:
    try:
        return secrets.resolve(subscription.url_ref).get_secret_value()
    except secrets.SecretUnavailable:  # a key gone: a new address replaces it
        return None


def subscription_not_found() -> NotFound:
    return NotFound(code="subscription.not_found")


class SubscriptionService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock

    def _repo(self, actor: Actor) -> SubscriptionRepository:
        return SubscriptionRepository(self.session, actor.org_id)

    async def create(
        self, actor: Actor, space_id: uuid.UUID, new: NewSubscription
    ) -> CalendarSubscription:
        await require(self.session, actor, Action.CALENDAR_MODERATE, space_id)
        url = normalise(new.url, get_settings())
        ref = secrets.encrypt(url)
        calendar = await CalendarService(self.session).create(
            actor,
            space_id,
            NewCalendar(new.name, new.color, new.time_zone, kind=CalendarKind.SUBSCRIPTION),
        )
        subscription = await self._repo(actor).add(
            CalendarSubscription(
                org_id=actor.org_id,
                calendar_id=calendar.id,
                space_id=space_id,
                url_ref=ref,
                host=host_of(url),
                next_fetch_at=self.clock.now(),
                failures=0,
                version=1,
            )
        )
        await self._audit(actor, "calendar.subscribed", subscription)
        return subscription

    async def list(
        self, actor: Actor, space_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[CalendarSubscription]:
        """The space's subscriptions (their calendars not archived), by id."""
        await require(self.session, actor, Action.CALENDAR_MODERATE, space_id)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).page(space_id, after, params.limit + 1)
        return pagination.id_page(rows, params.limit, lambda s: s.id)

    async def get(self, actor: Actor, subscription_id: uuid.UUID) -> CalendarSubscription:
        return await self._managed(actor, subscription_id, None)

    async def update(
        self,
        actor: Actor,
        subscription_id: uuid.UUID,
        version: int,
        *,
        url: str | None = None,
        paused: bool | None = None,
    ) -> CalendarSubscription:
        subscription = await self._managed(actor, subscription_id, version)
        changed: builtins.list[str] = []
        if url is not None:
            clean = normalise(url, get_settings())
            if clean != _stored(subscription):
                subscription.url_ref = secrets.encrypt(clean)
                subscription.host = host_of(clean)
                subscription.etag = subscription.body_sha256 = None
                self._due_now(subscription)
                changed.append("url")
        if paused is not None and paused != (subscription.paused_at is not None):
            if paused:
                subscription.paused_at = self.clock.now()
            else:
                self._due_now(subscription)
            changed.append("paused")
        if changed:
            subscription.version += 1
            await self.session.flush()
            await self._audit(actor, "calendar.subscription_changed", subscription, changed)
        return subscription

    async def fetch_now(self, actor: Actor, subscription_id: uuid.UUID) -> CalendarSubscription:
        subscription = await self._managed(actor, subscription_id, None)
        self._due_now(subscription)
        subscription.version += 1
        await self.session.flush()
        return subscription

    async def remove(self, actor: Actor, subscription_id: uuid.UUID, version: int) -> None:
        subscription = await self._managed(actor, subscription_id, version, calendar=True)
        calendar = await self._repo(actor).calendar(subscription)
        await archive_calendar(self.session, actor, calendar, subscription)

    def _due_now(self, subscription: CalendarSubscription) -> None:
        """Due at once, and running again: a paused one resumes, its failures gone. Its
        lease goes too (review M10c-B-1): a worker that stopped mid-round keeps no one
        waiting for it; every caller raises the version, so a fetch still running
        writes nothing (`subscription_outcome.held`)."""
        subscription.next_fetch_at = self.clock.now()
        subscription.leased_until = None
        subscription.paused_at = None
        subscription.failures = 0
        subscription.last_code = None

    async def _managed(
        self,
        actor: Actor,
        subscription_id: uuid.UUID,
        version: int | None,
        *,
        calendar: bool = False,
    ) -> CalendarSubscription:
        """The subscription, locked, for someone with `calendar.moderate` in its space,
        at the version the client read (if it names one). `calendar`: its calendar is
        changed too, so it is locked first (calendar before subscription on every
        path, re-check M10 8b, RC8b-1)."""
        repo = self._repo(actor)
        found = await repo.find(subscription_id, visible_space_ids(actor))
        if found is None:
            raise subscription_not_found()
        try:
            await require(self.session, actor, Action.CALENDAR_MODERATE, found.space_id)
        except NotFound:
            raise subscription_not_found() from None
        if calendar:
            await repo.lock_calendar(found.calendar_id)
        locked = await repo.find(subscription_id, visible_space_ids(actor), lock=True)
        if locked is None:  # removed meanwhile
            raise subscription_not_found()
        if version is not None and locked.version != version:
            raise Conflict(
                code="subscription.version_conflict",
                details={"current_version": locked.version},
            )
        return locked

    async def _audit(
        self,
        actor: Actor,
        action: str,
        subscription: CalendarSubscription,
        fields: "builtins.list[str] | None" = None,
    ) -> None:
        await audit_subscription(self.session, actor, action, subscription, fields)
