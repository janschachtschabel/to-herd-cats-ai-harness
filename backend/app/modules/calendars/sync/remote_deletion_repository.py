"""The SQL of copies' remote deletions (`remote_deletion_models.py`, task 16, review
R16-1): kept set-based before their event links go, read and forgotten by a round,
and the accounts holding some (woken by the outbox handler)."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, delete, exists, insert, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.sync.models import CalendarAccount, CalendarEventLink, CalendarLink
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion

_KEPT = ("org_id", "account_id", "calendar_remote_id", "remote_id", "etag")
_SERIES = aliased(CalendarEvent, name="series_gone")  # made once (module review M10a)


async def keep_copies_of_tombstones(session: AsyncSession, before: datetime) -> None:
    """Before the upkeep deletes the tombstones deleted before `before` (in every
    organisation, review R16-9): their copies' remote objects (and an override's, by
    its series too) kept, then the copies' event links gone, so nothing cascades
    unkept. Two statements, whatever the number."""
    old = select(_SERIES.id).where(_SERIES.deleted_at < before)
    gone = select(CalendarEvent.id).where(
        or_(CalendarEvent.deleted_at < before, CalendarEvent.series_id.in_(old))
    )
    copies = (
        select(
            CalendarEventLink.org_id,
            CalendarLink.account_id,
            CalendarLink.remote_id,
            CalendarEventLink.remote_id,
            CalendarEventLink.etag,
        )
        .join(CalendarLink, CalendarLink.id == CalendarEventLink.link_id)
        .where(
            CalendarEventLink.event_id.in_(gone),
            CalendarEventLink.copy_ours.is_(True),
            CalendarEventLink.withdrawn.is_(False),
        )
    )
    await session.execute(insert(CalendarRemoteDeletion).from_select(list(_KEPT), copies))
    await session.execute(
        delete(CalendarEventLink)
        .where(CalendarEventLink.copy.is_(True), CalendarEventLink.event_id.in_(gone))
        .execution_options(synchronize_session=False)
    )


class RemoteDeletionRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def _keep(self, *where: ColumnElement[bool]) -> list[uuid.UUID]:
        """Keeps the remote objects of the copies made here (not withdrawn already)
        that `where` names, in one INSERT … SELECT; the accounts concerned."""
        copies = (
            select(
                CalendarEventLink.org_id,
                CalendarLink.account_id,
                CalendarLink.remote_id,
                CalendarEventLink.remote_id,
                CalendarEventLink.etag,
            )
            .join(CalendarLink, CalendarLink.id == CalendarEventLink.link_id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.copy_ours.is_(True),
                CalendarEventLink.withdrawn.is_(False),
                *where,
            )
        )
        kept = await self.session.scalars(
            insert(CalendarRemoteDeletion)
            .from_select(list(_KEPT), copies)
            .returning(CalendarRemoteDeletion.account_id)
        )
        return sorted(set(kept.all()))

    def _of(self, rows: ColumnElement[bool]) -> ColumnElement[bool]:
        named = select(CalendarEvent.id).where(CalendarEvent.org_id == self.org_id, rows)
        return CalendarEventLink.event_id.in_(named)

    async def hold_copies_of(self, rows: ColumnElement[bool]) -> None:
        """The copies' event links of the event rows `rows`, locked `FOR UPDATE` in id
        order before the caller locks or deletes those rows (re-check RC16-2): a push,
        a mark and a read-back of another person's account take a copy's event link
        before its event, so an outright deletion does too. Their accounts are not
        locked here: the deleting path may hold its own account already (a round `FOR
        SHARE`, unlinking for update), and a mark that took one of theirs in id order
        would then wait for it in a circle."""
        stmt = (
            select(CalendarEventLink.id)
            .where(CalendarEventLink.copy.is_(True), self._of(rows))
            .order_by(CalendarEventLink.id)
            .with_for_update()
        )
        await self.session.execute(stmt)

    async def keep_copies_of(self, rows: ColumnElement[bool]) -> list[uuid.UUID]:
        """Before the event rows `rows` (a condition on `calendar_event`) go or are
        hidden: their copies' remote objects; the accounts concerned."""
        return await self._keep(self._of(rows))

    async def drop_copies_of(self, rows: ColumnElement[bool]) -> None:
        await self.drop_copy_links(self._of(rows))

    async def keep_copies_in(self, link_id: uuid.UUID) -> list[uuid.UUID]:
        """Before the link stops being a copy target (or goes): its copies."""
        return await self._keep(CalendarEventLink.link_id == link_id)

    async def holds_linked(self, link_id: uuid.UUID) -> bool:
        """Whether the link holds a remote event linked by its UID (a copy not ours)."""
        stmt = select(
            exists().where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.copy.is_(True),
                CalendarEventLink.copy_ours.is_(False),
            )
        )
        return bool(await self.session.scalar(stmt))

    async def keep_one(
        self, known: CalendarEventLink, account_id: uuid.UUID, calendar: str
    ) -> None:
        self.session.add(
            CalendarRemoteDeletion(
                org_id=self.org_id,
                account_id=account_id,
                calendar_remote_id=calendar,
                remote_id=known.remote_id,
                etag=known.etag,
            )
        )
        await self.session.flush()

    async def drop_copy_links(self, where: ColumnElement[bool]) -> None:
        """The copies' event links that `where` names go (their remote objects kept)."""
        await self.session.execute(
            delete(CalendarEventLink)
            .where(CalendarEventLink.org_id == self.org_id, CalendarEventLink.copy.is_(True), where)
            .execution_options(synchronize_session=False)
        )

    async def of_account(self, account_id: uuid.UUID, limit: int) -> list[CalendarRemoteDeletion]:
        stmt = (
            select(CalendarRemoteDeletion)
            .where(
                CalendarRemoteDeletion.org_id == self.org_id,
                CalendarRemoteDeletion.account_id == account_id,
            )
            .order_by(CalendarRemoteDeletion.created_at, CalendarRemoteDeletion.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def holds(self, account_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(
                CalendarRemoteDeletion.org_id == self.org_id,
                CalendarRemoteDeletion.account_id == account_id,
            )
        )
        return bool(await self.session.scalar(stmt))

    async def forget(self, ids: Sequence[uuid.UUID]) -> None:
        await self.session.execute(
            delete(CalendarRemoteDeletion).where(
                CalendarRemoteDeletion.org_id == self.org_id, CalendarRemoteDeletion.id.in_(ids)
            )
        )

    async def forget_remote(
        self, account_id: uuid.UUID, calendar_remote_id: str, remote_ids: Sequence[str]
    ) -> None:
        """An event link made or renamed under these remote ids owns their objects
        now: the account's kept deletions of them go (review M10b-A-1)."""
        if not remote_ids:
            return
        await self.session.execute(
            delete(CalendarRemoteDeletion).where(
                CalendarRemoteDeletion.org_id == self.org_id,
                CalendarRemoteDeletion.account_id == account_id,
                CalendarRemoteDeletion.calendar_remote_id == calendar_remote_id,
                CalendarRemoteDeletion.remote_id.in_(list(remote_ids)),
            )
        )

    async def hold_accounts(self, ids: Sequence[uuid.UUID]) -> list[uuid.UUID]:
        """The accounts `ids`, locked `FOR NO KEY UPDATE` in id order (accounts before
        anything else, review R13c-2); those still there."""
        stmt = (
            select(CalendarAccount.id)
            .where(CalendarAccount.org_id == self.org_id, CalendarAccount.id.in_(list(ids)))
            .order_by(CalendarAccount.id)
            .with_for_update(key_share=True)
        )
        return list((await self.session.scalars(stmt)).all())
