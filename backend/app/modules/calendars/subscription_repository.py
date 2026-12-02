"""The SQL of calendar subscriptions (plan M10 task 8b): the routes' (org-scoped,
`SubscriptionRepository`) and the fetch loop's (`FetchRepository`: one row by id
across organisations, as the loop claims them)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    all_,
    delete,
    exists,
    insert,
    literal,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access_repository import person_holds_role
from app.core.permissions import SpaceRole
from app.core.principal import PrincipalType
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.groups.models import GroupMember
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.spaces.models import SpaceMember
from app.modules.users.models import User

MODERATING = (SpaceRole.MODERATOR, SpaceRole.ADMIN)


class SubscriptionRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, subscription: CalendarSubscription) -> CalendarSubscription:
        self.session.add(subscription)
        await self.session.flush()
        return subscription

    async def find(
        self, subscription_id: uuid.UUID, space_ids: Select[uuid.UUID], *, lock: bool = False
    ) -> CalendarSubscription | None:
        """The subscription if its calendar is not archived and lies in one of
        `space_ids`, in one statement (one the caller may not see costs what an unknown
        id costs)."""
        stmt = select(CalendarSubscription).where(
            CalendarSubscription.org_id == self.org_id,
            CalendarSubscription.id == subscription_id,
            CalendarSubscription.space_id.in_(space_ids),
            _live_calendar(),
        )
        if lock:
            stmt = stmt.with_for_update(of=CalendarSubscription).execution_options(
                populate_existing=True
            )
        return await self.session.scalar(stmt)

    async def of_calendar(self, calendar_id: uuid.UUID) -> CalendarSubscription | None:
        """The calendar's subscription, locked (archiving the calendar ends it, a new
        zone makes it read the file whole again)."""
        stmt = (
            select(CalendarSubscription)
            .where(
                CalendarSubscription.org_id == self.org_id,
                CalendarSubscription.calendar_id == calendar_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)

    async def page(
        self, space_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> list[CalendarSubscription]:
        stmt = (
            select(CalendarSubscription)
            .where(
                CalendarSubscription.org_id == self.org_id,
                CalendarSubscription.space_id == space_id,
                _live_calendar(),
            )
            .order_by(CalendarSubscription.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(CalendarSubscription.id > after)
        return list((await self.session.scalars(stmt)).all())

    async def lock_calendar(self, calendar_id: uuid.UUID) -> None:
        """A subscription's calendar, locked for a change before its subscription (the
        one order of every path, RC8b-1; as `CalendarService` locks it)."""
        await self.session.execute(
            select(Calendar.id)
            .where(Calendar.org_id == self.org_id, Calendar.id == calendar_id)
            .with_for_update()
        )

    async def calendar(self, subscription: CalendarSubscription) -> Calendar:
        found = await self.session.scalar(
            select(Calendar).where(
                Calendar.org_id == self.org_id, Calendar.id == subscription.calendar_id
            )
        )
        assert found is not None  # the foreign key
        return found

    async def stale_series(
        self, calendar_id: uuid.UUID, keep: Sequence[str]
    ) -> list[CalendarEvent]:
        """The calendar's live series and single events whose UID is not in `keep`,
        locked like every write's lock of an event row (`FOR NO KEY UPDATE`)."""
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
                # one array parameter, never one per UID (RC8b-3: a statement takes
                # at most 32,767 parameters; a file may name far more)
                CalendarEvent.uid != all_(literal(list(keep), ARRAY(String))),
            )
            .order_by(CalendarEvent.id)
            # FOR UPDATE: they are deleted; a reminder's firing (`hold_keys`, KEY
            # SHARE SKIP LOCKED) leaves them for a later round, where they are gone
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def tombstones(self, calendar_id: uuid.UUID) -> list[uuid.UUID]:
        """The calendar's deleted rows (series and overrides), locked in id order to be
        deleted outright (re-check RC-M10a-1: a mirror keeps no tombstones)."""
        stmt = (
            select(CalendarEvent.id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.deleted_at.is_not(None),
            )
            .order_by(CalendarEvent.id)
            .with_for_update()
        )
        return list((await self.session.scalars(stmt)).all())

    async def noted_people(self, series_ids: Sequence[uuid.UUID]) -> list[uuid.UUID]:
        """The people holding a notification about one of the series or its overrides
        (the deletion takes those notifications along: their activity changes)."""
        rows = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id,
            or_(CalendarEvent.id.in_(series_ids), CalendarEvent.series_id.in_(series_ids)),
        )
        stmt = (
            select(Notification.user_id)
            .where(Notification.org_id == self.org_id, Notification.calendar_event_id.in_(rows))
            .distinct()
            .order_by(Notification.user_id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def delete_events(self, series_ids: Sequence[uuid.UUID]) -> None:
        """Deletes the rows outright; their overrides, attendees, reminders and
        notifications go by their foreign keys (`ON DELETE CASCADE`)."""
        await self.session.execute(
            delete(CalendarEvent).where(
                CalendarEvent.org_id == self.org_id, CalendarEvent.id.in_(series_ids)
            )
        )

    async def moderators(self, space_id: uuid.UUID) -> list[uuid.UUID]:
        """The active people who moderate the space through a membership of their own
        or of a group (`moderator` or `admin`) and hold that role there now. System
        admins without such a membership are left out, as for page proposals: they
        moderate everywhere and would hear of every space's subscriptions."""
        direct = exists().where(
            SpaceMember.space_id == space_id,
            SpaceMember.member_type == PrincipalType.USER,
            SpaceMember.member_id == User.id,
            SpaceMember.role.in_(MODERATING),
        )
        through_group = exists().where(
            SpaceMember.space_id == space_id,
            SpaceMember.member_type == PrincipalType.GROUP,
            SpaceMember.role.in_(MODERATING),
            GroupMember.group_id == SpaceMember.member_id,
            GroupMember.member_type == PrincipalType.USER,
            GroupMember.member_id == User.id,
        )
        stmt = (
            select(User.id)
            .where(
                User.org_id == self.org_id,
                or_(direct, through_group),
                person_holds_role(literal(space_id), SpaceRole.MODERATOR),
            )
            .order_by(User.id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def tell_paused(
        self, subscription_id: uuid.UUID, user_ids: Sequence[uuid.UUID]
    ) -> list[Notification]:
        """One `calendar_paused` notification per person (each pause tells again)."""
        if not user_ids:
            return []
        rows = [
            {
                "org_id": self.org_id,
                "user_id": user_id,
                "reason": NotificationReason.CALENDAR_PAUSED,
                "calendar_subscription_id": subscription_id,
            }
            for user_id in user_ids
        ]
        stmt = insert(Notification).values(rows).returning(Notification)
        return list((await self.session.scalars(stmt)).all())


def _live_calendar() -> ColumnElement[bool]:
    return exists().where(
        Calendar.id == CalendarSubscription.calendar_id, Calendar.archived_at.is_(None)
    )


@dataclass(frozen=True, slots=True)
class ToFetch:
    """What a fetch needs of a claimed subscription, copied out of its row (no session
    is held while the address answers)."""

    id: uuid.UUID
    org_id: uuid.UUID
    url_ref: str
    etag: str | None
    time_zone: str
    version: int
    body_sha256: bytes | None = None


async def all_subscriptions(session: AsyncSession) -> list[CalendarSubscription]:
    """Every subscription, in every organisation, locked: for the key rotation
    (`scripts/rotate_secrets.py`; the addresses are always `enc:`)."""
    stmt = select(CalendarSubscription).order_by(CalendarSubscription.id).with_for_update()
    return list((await session.scalars(stmt)).all())


class FetchRepository:
    """The loop's rows by id, across organisations (it claims them so)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def to_fetch(self, subscription_id: uuid.UUID, version: int) -> ToFetch | None:
        """What to fetch of the claimed row, or None when it changed since its claim
        (`version`) or is paused: a moderator's change between the claim and this read
        takes the fetch (module review M10a, B-3)."""
        row = (
            await self.session.execute(
                select(CalendarSubscription, Calendar.time_zone)
                .join(Calendar, Calendar.id == CalendarSubscription.calendar_id)
                .where(
                    CalendarSubscription.id == subscription_id,
                    CalendarSubscription.version == version,
                    CalendarSubscription.paused_at.is_(None),
                )
            )
        ).first()
        if row is None:
            return None
        sub, zone = row
        return ToFetch(
            sub.id, sub.org_id, sub.url_ref, sub.etag, zone, sub.version, sub.body_sha256
        )

    async def lock(self, subscription_id: uuid.UUID) -> CalendarSubscription | None:
        """The subscription locked, its calendar first (`FOR SHARE`): every path takes
        the calendar before its subscription (re-check M10 8b, RC8b-1). A calendar's
        change (`FOR UPDATE`) waits for a running write, the write for the change;
        each event the write inserts takes the calendar `FOR KEY SHARE` besides."""
        calendar_of = (
            select(CalendarSubscription.calendar_id)
            .where(CalendarSubscription.id == subscription_id)
            .scalar_subquery()
        )
        await self.session.execute(
            select(Calendar.id).where(Calendar.id == calendar_of).with_for_update(read=True)
        )
        stmt = (
            select(CalendarSubscription)
            .where(CalendarSubscription.id == subscription_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)
