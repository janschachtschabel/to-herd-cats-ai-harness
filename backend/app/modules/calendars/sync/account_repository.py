"""The SQL of a person's linked calendars as she manages them (plan M10 task 13c; what a
round does: `repository.py`, `event_link_repository.py`). Every query is scoped by the
organisation and, for a person's own rows, by her id: another's account or link is
None here, as an unknown id."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import (
    ColumnElement,
    DateTime,
    and_,
    case,
    delete,
    exists,
    func,
    literal,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar, CalendarSetting
from app.modules.calendars.sync.models import (
    MAX_FAILURES,
    AccountState,
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
)
from app.modules.spaces.models import Space, SpaceKind
from app.modules.users.models import User

SYNCING = (AccountState.ACTIVE, AccountState.FAILING)


@dataclass(frozen=True, slots=True)
class ListedLink:
    link: CalendarLink
    held_back: int  # changes here the provider holds a newer state of (`push.REMOTE_REFUSED`)


def held_back() -> ColumnElement[bool]:
    """Event links given up by a send (re-check RC13b-2): changed here, reconciled once,
    but without the ETag a send needs, until a read takes the remote state."""
    return and_(
        CalendarEventLink.state != EventLinkState.SYNCED,
        CalendarEventLink.etag.is_(None),
        CalendarEventLink.content_hash.is_not(None),
    )


class AccountRepository:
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

    async def live_series(self, calendar_id: uuid.UUID) -> Sequence[CalendarEvent]:
        """The calendar's live series and single events, locked as every write locks
        an event row (`FOR NO KEY UPDATE`)."""
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
            )
            .order_by(CalendarEvent.id)
            .with_for_update(key_share=True)
        )
        return (await self.session.scalars(stmt)).all()

    async def delete(self, row: CalendarAccount | CalendarLink) -> None:
        await self.session.delete(row)
        await self.session.flush()

    async def delete_tombstones(self, calendar_id: uuid.UUID) -> None:
        """The calendar's tombstones, outright (a mirror read anew keeps none)."""
        await self.session.execute(
            delete(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.deleted_at.is_not(None),
            )
            .execution_options(synchronize_session=False)
        )

    async def pause(self, user_id: uuid.UUID | None = None) -> int:
        """Every syncing account of the organisation (or of `user_id`) paused; how many.
        One refused or paused already keeps its state."""
        stmt = (
            update(CalendarAccount)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.state.in_(SYNCING),
            )
            .values(state=AccountState.PAUSED, version=CalendarAccount.version + 1)
            .returning(CalendarAccount.id)
            .execution_options(synchronize_session=False)
        )
        if user_id is not None:
            stmt = stmt.where(CalendarAccount.user_id == user_id)
        return len((await self.session.execute(stmt)).all())

    async def resume(self, now: datetime, user_id: uuid.UUID | None = None) -> int:
        """Every paused account of the organisation (or of `user_id`) whose person may
        sync again (active, no guest) resumed, due at once (never before its
        `not_before`); `failing` again when it had failed five times; how many."""
        person = exists().where(
            User.id == CalendarAccount.user_id,
            User.is_active.is_(True),
            User.system_role != SystemRole.GUEST,
        )
        state = case(
            (CalendarAccount.failures >= MAX_FAILURES, literal(AccountState.FAILING.value)),
            else_=literal(AccountState.ACTIVE.value),
        )
        at = func.greatest(literal(now, DateTime(timezone=True)), CalendarAccount.not_before)
        stmt = (
            update(CalendarAccount)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.state == AccountState.PAUSED,
                person,
            )
            .values(state=state, next_sync_at=at, version=CalendarAccount.version + 1)
            .returning(CalendarAccount.id)
            .execution_options(synchronize_session=False)
        )
        if user_id is not None:
            stmt = stmt.where(CalendarAccount.user_id == user_id)
        return len((await self.session.execute(stmt)).all())

    async def may_sync(self, user_id: uuid.UUID) -> bool:
        """Whether the organisation's switch is on and the person active and no guest
        (what `CalendarAccount.due` asks besides the account's own state)."""
        switch = exists().where(
            CalendarSetting.org_id == self.org_id, CalendarSetting.sync_enabled.is_(True)
        )
        found = await self.session.scalar(
            select(User.id).where(
                User.org_id == self.org_id,
                User.id == user_id,
                User.is_active.is_(True),
                User.system_role != SystemRole.GUEST,
                switch,
            )
        )
        return found is not None
