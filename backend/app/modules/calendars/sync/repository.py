"""The SQL of the sync engine around its accounts and links (plan M10 task 13b; what a
round does with single event links: `event_link_repository.py`). The loop claims
accounts across organisations (`lease_repository.claim`), so an account and its
person are first read by id (`account`, `user`); everything after is scoped by the
account's organisation."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import DateTime, and_, delete, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    LinkMode,
    LinkStatus,
    Provider,
)
from app.modules.connectors.models import Connector
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User

# The calendars a link may mirror into (review R13b-1: also a guard for task 13c).
LINKABLE_KINDS = (CalendarKind.LOCAL, CalendarKind.EXTERNAL)


@dataclass(frozen=True, slots=True)
class LinkInfo:
    """A link as a round works it (read once, at its start). `own`: its calendar is a
    `local` or `external` calendar of the account's person's own personal space; a
    round neither reads nor sends any other (review R13b-1)."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    remote_id: str
    mode: LinkMode
    sync_token: str | None
    time_zone: str
    sync_page: str | None = None
    own: bool = True
    copy_target: bool = False  # its account's copy target (task 16, `copies.py`)


async def account(
    session: AsyncSession, account_id: uuid.UUID, *, lock: bool = False, share: bool = False
) -> CalendarAccount | None:
    """The account by id (any organisation: the loop claimed it), read afresh; locked
    `FOR UPDATE` (`lock`) or `FOR SHARE` (`share`)."""
    stmt = (
        select(CalendarAccount)
        .where(CalendarAccount.id == account_id)
        .execution_options(populate_existing=True)
    )
    if lock or share:
        stmt = stmt.with_for_update(read=share and not lock)
    found: CalendarAccount | None = await session.scalar(stmt)
    return found


async def user(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    """An account's person by id (the account's foreign key names her)."""
    found: User | None = await session.scalar(select(User).where(User.id == user_id))
    return found


ELSEWHERE = "event.organised_elsewhere"
LOSSY_READ = "calendar_sync.lossy_read"


class SyncRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def connector(self, connector_id: uuid.UUID) -> Connector | None:
        found: Connector | None = await self.session.scalar(
            select(Connector).where(Connector.org_id == self.org_id, Connector.id == connector_id)
        )
        return found

    async def links(self, account_id: uuid.UUID, user_id: uuid.UUID) -> list[LinkInfo]:
        """The account's links that are read (`ok`), with their calendars' zones and
        whether each calendar is the person's own (`LinkInfo.own`); a link of an
        archived calendar is left."""
        own = and_(
            Calendar.kind.in_(LINKABLE_KINDS),
            Space.kind == SpaceKind.PERSONAL,
            Space.owner_user_id == user_id,
        )
        target = and_(
            CalendarAccount.copy_link_id == CalendarLink.id, CalendarLink.mode == LinkMode.TWO_WAY
        )
        stmt = (
            select(CalendarLink, Calendar.time_zone, own, target)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .join(Calendar, Calendar.id == CalendarLink.calendar_id)
            .join(Space, Space.id == Calendar.space_id)
            .where(
                CalendarLink.org_id == self.org_id,
                CalendarLink.account_id == account_id,
                CalendarLink.state == LinkStatus.OK,
                Calendar.archived_at.is_(None),
            )
            .order_by(CalendarLink.id)
        )
        return [
            LinkInfo(
                link.id,
                link.calendar_id,
                link.remote_id,
                LinkMode(link.mode),
                link.sync_token,
                zone,
                link.sync_page,
                bool(is_own),
                bool(is_target),
            )
            for link, zone, is_own, is_target in (await self.session.execute(stmt)).all()
        ]

    async def delivers(self, calendar_id: uuid.UUID) -> bool:
        """Whether a provider tells the calendar's outside addresses (task 16, decision
        7): a `two_way` link of a Google account to the calendar, read (`ok`) and the
        account's person's own (a round sends no other), `sendUpdates=all`."""
        stmt = (
            select(CalendarLink.id)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .join(Calendar, Calendar.id == CalendarLink.calendar_id)
            .join(Space, Space.id == Calendar.space_id)
            .where(
                CalendarLink.org_id == self.org_id,
                CalendarLink.calendar_id == calendar_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
                CalendarLink.state == LinkStatus.OK,
                CalendarAccount.provider == Provider.GOOGLE,
                Calendar.kind.in_(LINKABLE_KINDS),
                Space.kind == SpaceKind.PERSONAL,
                Space.owner_user_id == CalendarAccount.user_id,
            )
            .limit(1)
        )
        return await self.session.scalar(stmt) is not None

    async def link(self, link_id: uuid.UUID) -> CalendarLink | None:
        found: CalendarLink | None = await self.session.scalar(
            select(CalendarLink)
            .where(CalendarLink.org_id == self.org_id, CalendarLink.id == link_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return found

    async def calendar(self, calendar_id: uuid.UUID) -> Calendar:
        found = await self.session.scalar(
            select(Calendar).where(Calendar.org_id == self.org_id, Calendar.id == calendar_id)
        )
        assert found is not None  # the link's foreign key
        return found

    async def event_row(self, event_id: uuid.UUID) -> CalendarEvent | None:
        """An event row by id, as stored (a tombstone too)."""
        found: CalendarEvent | None = await self.session.scalar(
            select(CalendarEvent).where(
                CalendarEvent.org_id == self.org_id, CalendarEvent.id == event_id
            )
        )
        return found

    async def hold_accounts_of_event(
        self, event_id: uuid.UUID, also: Sequence[uuid.UUID] = ()
    ) -> None:
        """The accounts of the event's links in a `two_way` linked calendar (and `also`:
        the accounts that may copy it, task 16), locked `FOR NO KEY UPDATE` in id
        order before any of those links (review R13c-2: the account before its links,
        as unlinking and disconnecting take them)."""
        theirs = (
            select(CalendarLink.account_id)
            .join(CalendarEventLink, CalendarEventLink.link_id == CalendarLink.id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.event_id == event_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
            )
        )
        await self.session.execute(
            select(CalendarAccount.id)
            .where(
                CalendarAccount.org_id == self.org_id,
                or_(CalendarAccount.id.in_(theirs), CalendarAccount.id.in_(list(also))),
            )
            .order_by(CalendarAccount.id)
            .with_for_update(key_share=True)  # FOR NO KEY UPDATE
        )

    async def links_of_event(
        self, event_id: uuid.UUID
    ) -> list[tuple[CalendarEventLink, uuid.UUID, uuid.UUID]]:
        """The event's links in a `two_way` linked calendar of the organisation, each
        with its account and the account's person (for the outbox handler), locked
        (their accounts first: `hold_accounts_of_event`)."""
        stmt = (
            select(CalendarEventLink, CalendarAccount.id, CalendarAccount.user_id)
            .join(CalendarLink, CalendarLink.id == CalendarEventLink.link_id)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.event_id == event_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
            )
            .with_for_update(of=CalendarEventLink)
        )
        return [
            (found, account_id, user_id)
            for found, account_id, user_id in (await self.session.execute(stmt)).all()
        ]

    async def two_way_account(self, calendar_id: uuid.UUID) -> uuid.UUID | None:
        """The account of the calendar's `two_way` link, if it has one."""
        found: uuid.UUID | None = await self.session.scalar(
            select(CalendarLink.account_id).where(
                CalendarLink.org_id == self.org_id,
                CalendarLink.calendar_id == calendar_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
            )
        )
        return found

    async def bring_forward(self, account_id: uuid.UUID, now: datetime) -> None:
        """The account is due at `now` unless it is sooner, never before its
        `not_before` (a provider's wait or a failure's backoff, review R13b-4)."""
        at = func.greatest(literal(now, DateTime(timezone=True)), CalendarAccount.not_before)
        await self.session.execute(
            update(CalendarAccount)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.id == account_id,
                CalendarAccount.next_sync_at > at,
            )
            .values(next_sync_at=at)
            .execution_options(synchronize_session=False)
        )

    async def mode_of(self, calendar_id: uuid.UUID) -> LinkMode | None:
        """The mode of the calendar's link (None: not linked)."""
        found = await self.session.scalar(
            select(CalendarLink.mode).where(
                CalendarLink.org_id == self.org_id, CalendarLink.calendar_id == calendar_id
            )
        )
        return LinkMode(found) if found is not None else None

    async def held_here(self, event_id: uuid.UUID) -> str | None:
        """Why the event takes only `busy` here, as the refusal's code: it mirrors a
        remote one its account's person does not organise (I12,
        `event.organised_elsewhere`), or one whose last read left something out
        (review R14-3, `calendar_sync.lossy_read`); None when neither."""
        found = (
            await self.session.execute(
                select(CalendarEventLink.organiser_is_self, CalendarEventLink.lossy).where(
                    CalendarEventLink.org_id == self.org_id,
                    CalendarEventLink.event_id == event_id,
                    CalendarEventLink.copy.is_(False),  # a copy holds nothing here (task 16)
                )
            )
        ).all()
        if any(not mine for mine, _ in found):
            return ELSEWHERE
        if any(lossy for _, lossy in found):
            return LOSSY_READ
        return None

    async def tell(self, user_id: uuid.UUID, account_id: uuid.UUID) -> Notification | None:
        """The one `calendar_sync` notification about the account for its person,
        renewed (unread, on top: an earlier one goes) unless this transaction wrote it
        already (a second cause in one transaction tells once); the new row, or None."""
        about = and_(
            Notification.org_id == self.org_id,
            Notification.user_id == user_id,
            Notification.calendar_account_id == account_id,
            Notification.reason == NotificationReason.CALENDAR_SYNC,
        )
        await self.session.execute(
            delete(Notification).where(about, Notification.created_at < func.now())
        )
        row = {
            "org_id": self.org_id,
            "user_id": user_id,
            "reason": NotificationReason.CALENDAR_SYNC,
            "calendar_account_id": account_id,
            "created_at": func.now(),
        }
        stmt = (
            insert(Notification)
            .values([row])
            .on_conflict_do_nothing(
                index_elements=["user_id", "calendar_account_id", "reason"],
                index_where=Notification.calendar_account_id.is_not(None),
            )
            .returning(Notification)
        )
        told: Notification | None = await self.session.scalar(stmt)
        return told
