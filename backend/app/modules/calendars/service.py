"""Calendars per space (plan M10 decisions 2 and 3).

Rights only from `core/access.py`: reading needs `calendar.read` in the calendar's
space, making, renaming, recolouring and archiving `calendar.moderate`. A calendar the
caller may not see, an archived one and an unknown id all answer 404
`calendar.not_found`, at the same cost (`CalendarRepository.find`: one statement).

The lists hold for admins as for anyone (C1): `list` shows the calendars of the spaces
the person belongs to (`access.member_space_ids`); another space's calendars an admin
reaches only by naming the space (`list_in`, `readable`), which goes through
`access.require` and is audited for team and personal spaces (spec 5.5).

At most `MAX_CALENDARS_PER_SPACE` calendars that are not archived per space (409
`calendar.limit`), counted under the space's row lock. Every change names the version
it read (409 `calendar.version_conflict`). A default calendar cannot be archived (409
`calendar.default_kept`). Archiving empties the calendar at once (its events go for
everyone, invitations included; review M10c-C-2/C-3, `archiving.py`). Archiving a
subscription's calendar ends the subscription
in the same transaction (deleted, its address with it; `calendar.unsubscribed`);
a linked calendar is let go first (409 `calendar.unlink_first`: `DELETE
/api/calendar/links/{id}`, task 13c; a round holds its account while it writes). A
calendar's `time_zone` (IANA; 422
`calendar.invalid_time_zone` otherwise) is the zone of a new event that names none,
and where its all-day days start: changing it reckons their reminders anew
(`reminder_effects.rezone`) and makes a subscription read its file whole again.

Making, changing and archiving a calendar each emit one outbox event (ids only,
`live.announce`), which the space's members receive as `calendar.changed` (review
M10c-C-4).

`require` writes an admin's `space.admin_access` in the request's transaction; when a
change after it is refused (409) and the request rolls back, `audit/kept.py` writes the
entry again in a transaction of its own (review M10 task 1, R1-M2; M10a-A-8).
"""

import builtins
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, member_space_ids, require, visible_space_ids
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.calendars import zones
from app.modules.calendars.archiving import archive_calendar
from app.modules.calendars.defaults import ensure_default, ensure_defaults, wants_default
from app.modules.calendars.emptying import empty_calendar
from app.modules.calendars.live import CHANGED, MADE, announce
from app.modules.calendars.models import (
    DEFAULT_TIME_ZONE,
    MAX_CALENDARS_PER_SPACE,
    Calendar,
    CalendarColor,
    CalendarKind,
)
from app.modules.calendars.reminder_effects import rezone
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.subscription_repository import SubscriptionRepository
from app.modules.calendars.sync.account_repository import AccountRepository

EDITABLE = ("name", "color", "time_zone")


@dataclass(frozen=True, slots=True)
class NewCalendar:
    name: str
    color: CalendarColor = CalendarColor.BLUE
    time_zone: str = DEFAULT_TIME_ZONE
    kind: CalendarKind = CalendarKind.LOCAL  # `subscription`: made by its subscription


def _archivable(calendar: Calendar, version: int) -> None:
    if calendar.version != version:
        raise Conflict(
            code="calendar.version_conflict", details={"current_version": calendar.version}
        )
    if calendar.is_default:
        raise Conflict("A default calendar is kept", code="calendar.default_kept")


def calendar_not_found() -> NotFound:
    return NotFound(code="calendar.not_found")


def _check_zone(time_zone: str) -> None:
    try:
        zones.zone(time_zone)
    except zones.ZoneUnknown:
        raise ValidationFailed(code="calendar.invalid_time_zone") from None


class CalendarService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _repo(self, actor: Actor) -> CalendarRepository:
        return CalendarRepository(self.session, actor.org_id)

    async def list(self, actor: Actor, params: PageParams) -> pagination.Page[Calendar]:
        """The calendars of the spaces the actor belongs to (never by admin power)."""
        await ensure_defaults(self.session, actor)
        return await self._page(actor, member_space_ids(actor), params)

    async def list_in(
        self, actor: Actor, space_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[Calendar]:
        """The space's calendars, for whoever may read them there (the named way:
        an admin's look into a foreign team or personal space is audited)."""
        await require(self.session, actor, Action.CALENDAR_READ, space_id)
        await ensure_defaults(self.session, actor, only=space_id)
        return await self._page(actor, [space_id], params)

    async def readable(self, actor: Actor, calendar_id: uuid.UUID) -> Calendar:
        """A calendar the actor may read (404 `calendar.not_found` otherwise); an
        admin outside the space reaches it through `require`, audited."""
        calendar = await self._repo(actor).find(calendar_id, visible_space_ids(actor))
        if calendar is None:
            raise calendar_not_found()
        try:
            await require(self.session, actor, Action.CALENDAR_READ, calendar.space_id)
        except NotFound:
            raise calendar_not_found() from None
        return calendar

    async def create(self, actor: Actor, space_id: uuid.UUID, new: NewCalendar) -> Calendar:
        await require(self.session, actor, Action.CALENDAR_MODERATE, space_id)
        _check_zone(new.time_zone)
        repo = self._repo(actor)
        space = await repo.lock_space(space_id)
        if space is None:  # gone since the check
            raise NotFound(code="space.not_found")
        if wants_default(space):  # the default comes first and counts
            await ensure_default(self.session, actor, space_id)
        if await repo.count_active(space_id) >= MAX_CALENDARS_PER_SPACE:
            raise Conflict(
                f"At most {MAX_CALENDARS_PER_SPACE} calendars per space",
                code="calendar.limit",
            )
        made = await repo.add(
            Calendar(
                org_id=actor.org_id,
                space_id=space_id,
                name=new.name,
                color=new.color,
                time_zone=new.time_zone,
                kind=new.kind,
            )
        )
        await announce(self.session, actor, MADE, space_id, made.id)
        return made

    async def update(
        self, actor: Actor, calendar_id: uuid.UUID, version: int, values: dict[str, Any]
    ) -> Calendar:
        """`values`: the fields the client sent (none of them null)."""
        calendar = await self._managed(actor, calendar_id, version)
        if "time_zone" in values:
            _check_zone(values["time_zone"])
        changed = [n for n in EDITABLE if n in values and values[n] != getattr(calendar, n)]
        if not changed:
            return calendar
        before = calendar.time_zone
        for name in changed:
            setattr(calendar, name, values[name])
        calendar.version += 1
        await self.session.flush()
        if "time_zone" in changed:
            await rezone(self.session, calendar, before)
            await self._reread(actor, calendar)
        await announce(self.session, actor, CHANGED, calendar.space_id, calendar.id)
        return calendar

    async def _reread(self, actor: Actor, calendar: Calendar) -> None:
        """A subscription's file is read whole again after its calendar's zone changed
        (floating times were read in the old one): its ETag and body digest go, and a fetch begun
        before takes nothing (`version` rises; review M10 8b, R8b-7)."""
        repo = SubscriptionRepository(self.session, actor.org_id)
        subscription = await repo.of_calendar(calendar.id)
        if subscription is not None:
            subscription.etag = subscription.body_sha256 = None
            subscription.version += 1
            await self.session.flush()

    async def archive(self, actor: Actor, calendar_id: uuid.UUID, version: int) -> None:
        """Gone for everyone and for good: out of every list, 404 by id, and emptied
        (`archiving.archive_calendar`, review M10c-C-2/C-3). A default calendar is kept
        (409 `calendar.default_kept`): it is made once and there is no way back from
        archiving. A local calendar's events go before it is locked (their copies'
        event links, then the rows: the order of linked calendars, review R13c-2, as
        `sync/releasing.release`); a subscription's after, in its fetch's order. A
        refusal after rolls them back with the rest."""
        found = await self._moderated(actor, calendar_id)
        _archivable(found, version)  # judged again under the lock: nothing deleted first
        if found.kind == CalendarKind.LOCAL:
            await empty_calendar(self.session, actor, found.space_id, found.id)
        calendar = await self._managed(actor, calendar_id, version)
        _archivable(calendar, version)
        if await AccountRepository(self.session, actor.org_id).link_of_calendar(calendar.id):
            raise Conflict("The calendar is linked", code="calendar.unlink_first")
        subscription = await SubscriptionRepository(self.session, actor.org_id).of_calendar(
            calendar.id
        )
        await archive_calendar(self.session, actor, calendar, subscription)

    async def _moderated(self, actor: Actor, calendar_id: uuid.UUID) -> Calendar:
        """The calendar, there for someone with `calendar.moderate` in its space (not
        locked), else 404."""
        calendar = await self._repo(actor).find(calendar_id, visible_space_ids(actor))
        if calendar is None:
            raise calendar_not_found()
        try:
            await require(self.session, actor, Action.CALENDAR_MODERATE, calendar.space_id)
        except NotFound:
            raise calendar_not_found() from None
        return calendar

    async def _managed(self, actor: Actor, calendar_id: uuid.UUID, version: int) -> Calendar:
        """The calendar, locked for a change by someone with `calendar.moderate` in
        its space, at the version the client read."""
        await self._moderated(actor, calendar_id)
        locked = await self._repo(actor).find(calendar_id, visible_space_ids(actor), lock=True)
        if locked is None:  # archived meanwhile
            raise calendar_not_found()
        if locked.version != version:
            raise Conflict(
                code="calendar.version_conflict", details={"current_version": locked.version}
            )
        return locked

    async def _page(
        self,
        actor: Actor,
        space_ids: Select[uuid.UUID] | builtins.list[uuid.UUID],
        params: PageParams,
    ) -> pagination.Page[Calendar]:
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows: builtins.list[Calendar] = await self._repo(actor).page(
            space_ids, after, params.limit + 1
        )
        return pagination.id_page(rows, params.limit, lambda c: c.id)
