"""The SQL of the sync engine (plan M10 task 13b). The loop claims accounts across
organisations (`lease_repository.claim`), so an account is first read by id
(`account`); everything after is scoped by its organisation."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import DateTime, String, all_, delete, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    CalendarSyncConflict,
    EventLinkState,
    LinkMode,
    LinkStatus,
)
from app.modules.connectors.models import Connector


@dataclass(frozen=True, slots=True)
class LinkInfo:
    """A link as a round works it (read once, at its start)."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    remote_id: str
    mode: LinkMode
    sync_token: str | None
    time_zone: str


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


class SyncRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def connector(self, connector_id: uuid.UUID) -> Connector | None:
        found: Connector | None = await self.session.scalar(
            select(Connector).where(Connector.org_id == self.org_id, Connector.id == connector_id)
        )
        return found

    async def links(self, account_id: uuid.UUID) -> list[LinkInfo]:
        """The account's links that are read (`ok`), with their calendars' zones; a
        link of an archived calendar is left."""
        stmt = (
            select(CalendarLink, Calendar.time_zone)
            .join(Calendar, Calendar.id == CalendarLink.calendar_id)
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
            )
            for link, zone in (await self.session.execute(stmt)).all()
        ]

    async def link(self, link_id: uuid.UUID) -> CalendarLink | None:
        found: CalendarLink | None = await self.session.scalar(
            select(CalendarLink)
            .where(CalendarLink.org_id == self.org_id, CalendarLink.id == link_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return found

    async def calendar(self, calendar_id: uuid.UUID) -> Calendar:
        found = await self.session.get(Calendar, calendar_id)
        assert found is not None and found.org_id == self.org_id  # the link's foreign key
        return found

    async def event_link(self, link_id: uuid.UUID, remote_id: str) -> CalendarEventLink | None:
        found: CalendarEventLink | None = await self.session.scalar(
            select(CalendarEventLink)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.remote_id == remote_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return found

    async def event_link_by_id(self, event_link_id: uuid.UUID) -> CalendarEventLink | None:
        found: CalendarEventLink | None = await self.session.scalar(
            select(CalendarEventLink)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.id == event_link_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return found

    async def known(self, link_id: uuid.UUID, remote_ids: Sequence[str]) -> set[str]:
        """Which of `remote_ids` the link holds already."""
        stmt = select(CalendarEventLink.remote_id).where(
            CalendarEventLink.org_id == self.org_id,
            CalendarEventLink.link_id == link_id,
            CalendarEventLink.remote_id == func.any(literal(list(remote_ids), ARRAY(String))),
        )
        return set((await self.session.scalars(stmt)).all())

    async def count(self, link_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            CalendarEventLink.org_id == self.org_id, CalendarEventLink.link_id == link_id
        )
        return int(await self.session.scalar(stmt) or 0)

    async def unseen(self, link_id: uuid.UUID, seen: Sequence[str]) -> list[CalendarEventLink]:
        """The link's reconciled events a full read did not meet (gone remotely),
        locked; ones made here and not yet confirmed are left (never sent)."""
        stmt = (
            select(CalendarEventLink)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.content_hash.is_not(None),
                # one array parameter (a full read may meet 20,000 ids)
                CalendarEventLink.remote_id != all_(literal(list(seen), ARRAY(String))),
            )
            .order_by(CalendarEventLink.id)
            .with_for_update()
        )
        return list((await self.session.scalars(stmt)).all())

    async def to_push(self, link_id: uuid.UUID, limit: int) -> list[uuid.UUID]:
        """The link's events changed here or not yet confirmed (`pending`, `dirty`)."""
        stmt = (
            select(CalendarEventLink.id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.state != EventLinkState.SYNCED,
            )
            .order_by(CalendarEventLink.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def unlinked(
        self, link_id: uuid.UUID, calendar_id: uuid.UUID, limit: int
    ) -> list[uuid.UUID]:
        """The calendar's live series and single events that the link holds no remote
        object for (made here)."""
        linked = select(CalendarEventLink.event_id).where(
            CalendarEventLink.link_id == link_id,
            CalendarEventLink.event_id == CalendarEvent.id,
        )
        stmt = (
            select(CalendarEvent.id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
                ~linked.exists(),
            )
            .order_by(CalendarEvent.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def add_event_link(self, row: CalendarEventLink) -> CalendarEventLink:
        self.session.add(row)
        await self.session.flush()
        return row

    async def delete_event_link(self, row: CalendarEventLink) -> None:
        await self.session.delete(row)
        await self.session.flush()

    async def add_conflict(self, row: CalendarSyncConflict) -> None:
        self.session.add(row)
        await self.session.flush()

    async def links_of_event(
        self, event_id: uuid.UUID
    ) -> list[tuple[CalendarEventLink, LinkInfo, uuid.UUID]]:
        """The event's links in a `two_way` linked calendar of the organisation, each
        with its link and account (for the outbox handler), locked."""
        stmt = (
            select(CalendarEventLink, CalendarLink, Calendar.time_zone)
            .join(CalendarLink, CalendarLink.id == CalendarEventLink.link_id)
            .join(Calendar, Calendar.id == CalendarLink.calendar_id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.event_id == event_id,
                CalendarLink.mode == LinkMode.TWO_WAY,
            )
            .with_for_update(of=CalendarEventLink)
        )
        return [
            (
                found,
                LinkInfo(
                    link.id,
                    link.calendar_id,
                    link.remote_id,
                    LinkMode(link.mode),
                    link.sync_token,
                    zone,
                ),
                link.account_id,
            )
            for found, link, zone in (await self.session.execute(stmt)).all()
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

    async def organised_elsewhere(self, event_id: uuid.UUID) -> bool:
        """Whether the event mirrors a remote one its account's person does not
        organise (I12)."""
        found = await self.session.scalar(
            select(CalendarEventLink.id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.event_id == event_id,
                CalendarEventLink.organiser_is_self.is_(False),
            )
            .limit(1)
        )
        return found is not None

    async def purge_tombstones(self, event_id: uuid.UUID, *, with_series: bool = False) -> None:
        """Deletes outright the tombstones of the series' overrides (and, `with_series`,
        the series' own once it is a tombstone): a linked calendar keeps none once the
        provider holds the deletion (re-check M10a: tombstones of a mirror pile up)."""
        gone = CalendarEvent.series_id == event_id
        if with_series:
            gone = or_(gone, CalendarEvent.id == event_id)
        await self.session.execute(
            delete(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                gone,
                CalendarEvent.deleted_at.is_not(None),
            )
            .execution_options(synchronize_session=False)
        )
