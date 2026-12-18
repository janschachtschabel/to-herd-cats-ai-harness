"""The SQL of a person's linked calendars as she manages them (plan M10 task 13c; what a
round does: `repository.py`, `event_link_repository.py`). Every query is scoped by the
organisation and, for a person's own rows, by her id: another's account or link is
None here, as an unknown id. Pausing and resuming many at once: `standing_repository.py`."""

import uuid
from dataclasses import dataclass

from sqlalchemy import (
    ColumnElement,
    and_,
    func,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
)
from app.modules.calendars.sync.standing_repository import (
    PAUSED_BY_PERSON as PAUSED_BY_PERSON,
)
from app.modules.calendars.sync.standing_repository import SYNCING as SYNCING
from app.modules.calendars.sync.standing_repository import StandingRepository
from app.modules.spaces.models import Space, SpaceKind


@dataclass(frozen=True, slots=True)
class ListedLink:
    link: CalendarLink
    held_back: int  # changes here the provider holds a newer state of (`push_read.REMOTE_REFUSED`)


def held_back() -> ColumnElement[bool]:
    """Event links given up by a send (re-check RC13b-2): changed here, reconciled once,
    but without the ETag a send needs, until a read takes the remote state."""
    return and_(
        CalendarEventLink.state != EventLinkState.SYNCED,
        CalendarEventLink.etag.is_(None),
        CalendarEventLink.content_hash.is_not(None),
    )


class AccountRepository(StandingRepository):
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, row: CalendarAccount | CalendarLink) -> None:
        self.session.add(row)
        await self.session.flush()

    async def own(
        self, account_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False
    ) -> CalendarAccount | None:
        stmt = select(CalendarAccount).where(
            CalendarAccount.org_id == self.org_id,
            CalendarAccount.id == account_id,
            CalendarAccount.user_id == user_id,
        )
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        found: CalendarAccount | None = await self.session.scalar(stmt)
        return found

    async def own_page(
        self, user_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> list[CalendarAccount]:
        stmt = (
            select(CalendarAccount)
            .where(CalendarAccount.org_id == self.org_id, CalendarAccount.user_id == user_id)
            .order_by(CalendarAccount.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(CalendarAccount.id > after)
        return list((await self.session.scalars(stmt)).all())

    async def count_own(self, user_id: uuid.UUID) -> int:
        found = await self.session.scalar(
            select(func.count()).where(
                CalendarAccount.org_id == self.org_id, CalendarAccount.user_id == user_id
            )
        )
        return int(found or 0)

    async def of_connector(self, connector_id: uuid.UUID) -> list[CalendarAccount]:
        """The accounts on a connector, locked (whoever owns them)."""
        stmt = (
            select(CalendarAccount)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.connector_id == connector_id,
            )
            .order_by(CalendarAccount.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def personal_space(self, user_id: uuid.UUID) -> uuid.UUID | None:
        found: uuid.UUID | None = await self.session.scalar(
            select(Space.id).where(
                Space.org_id == self.org_id,
                Space.kind == SpaceKind.PERSONAL,
                Space.owner_user_id == user_id,
            )
        )
        return found

    async def own_link(
        self, link_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False
    ) -> tuple[CalendarLink, CalendarAccount] | None:
        """A link of one of her accounts, with its account; locked (account first, as
        a round's write takes them)."""
        stmt = (
            select(CalendarLink, CalendarAccount)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .where(
                CalendarLink.org_id == self.org_id,
                CalendarLink.id == link_id,
                CalendarAccount.user_id == user_id,
            )
        )
        found = (await self.session.execute(stmt)).first()
        if found is None:
            return None
        link, account = found
        if lock:
            locked = await self.own(account.id, user_id, lock=True)
            again = await self.link(link.id, lock=True)
            if locked is None or again is None:
                return None
            return again, locked
        return link, account

    async def calendar(self, calendar_id: uuid.UUID) -> Calendar | None:
        """A link's calendar while it is not archived, locked."""
        found: Calendar | None = await self.session.scalar(
            select(Calendar)
            .where(
                Calendar.org_id == self.org_id,
                Calendar.id == calendar_id,
                Calendar.archived_at.is_(None),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return found

    async def link_of_calendar(self, calendar_id: uuid.UUID) -> CalendarLink | None:
        found: CalendarLink | None = await self.session.scalar(
            select(CalendarLink).where(
                CalendarLink.org_id == self.org_id, CalendarLink.calendar_id == calendar_id
            )
        )
        return found

    async def link(self, link_id: uuid.UUID, *, lock: bool = False) -> CalendarLink | None:
        stmt = select(CalendarLink).where(
            CalendarLink.org_id == self.org_id, CalendarLink.id == link_id
        )
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        found: CalendarLink | None = await self.session.scalar(stmt)
        return found

    async def links_of(self, account_id: uuid.UUID) -> list[CalendarLink]:
        """The account's links, locked."""
        stmt = (
            select(CalendarLink)
            .where(CalendarLink.org_id == self.org_id, CalendarLink.account_id == account_id)
            .order_by(CalendarLink.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def link_page(
        self,
        account_id: uuid.UUID,
        after: uuid.UUID | None,
        limit: int,
        *,
        only: uuid.UUID | None = None,
    ) -> list[ListedLink]:
        """The account's links by id, each with what it holds back (`only`: one)."""
        counted = (
            select(func.count())
            .where(CalendarEventLink.link_id == CalendarLink.id, held_back())
            .correlate(CalendarLink)
            .scalar_subquery()
        )
        stmt = (
            select(CalendarLink, counted)
            .where(CalendarLink.org_id == self.org_id, CalendarLink.account_id == account_id)
            .order_by(CalendarLink.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(CalendarLink.id > after)
        if only is not None:
            stmt = stmt.where(CalendarLink.id == only)
        return [ListedLink(link, int(n)) for link, n in (await self.session.execute(stmt)).all()]

    async def linked(self, account_id: uuid.UUID) -> dict[str, uuid.UUID]:
        """The account's links by remote calendar."""
        stmt = select(CalendarLink.remote_id, CalendarLink.id).where(
            CalendarLink.org_id == self.org_id, CalendarLink.account_id == account_id
        )
        return {remote: link_id for remote, link_id in (await self.session.execute(stmt)).all()}

    async def delete(self, row: CalendarAccount | CalendarLink) -> None:
        await self.session.delete(row)
        await self.session.flush()
