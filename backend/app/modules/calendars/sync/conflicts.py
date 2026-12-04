"""The local versions a person's events lost against their provider's (plan M10
decision 14, task 13c): hers alone, newest first, read-only; she dismisses one when she
is done with it (else it goes after 30 days, `core/retention.py`). Nothing writes one
back: she copies what she wants into the event herself. Another's id, an admin's view
included, answers 404 `calendar_sync.conflict_not_found`, as an unknown one."""

import builtins
import uuid

from sqlalchemy import ColumnElement, and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Actor
from app.core.errors import NotFound
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.calendars.sync.accounts import person_only
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict


def conflict_not_found() -> NotFound:
    return NotFound(code="calendar_sync.conflict_not_found")


class ConflictRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id
        self.user_id = user_id

    def _own(self) -> ColumnElement[bool]:
        return and_(
            CalendarSyncConflict.org_id == self.org_id,
            CalendarSyncConflict.user_id == self.user_id,
        )

    async def page(
        self, before: uuid.UUID | None, limit: int
    ) -> builtins.list[CalendarSyncConflict]:
        """Newest first: ids are UUIDv7, so by id descending."""
        stmt = (
            select(CalendarSyncConflict)
            .where(self._own())
            .order_by(CalendarSyncConflict.id.desc())
            .limit(limit)
        )
        if before is not None:
            stmt = stmt.where(CalendarSyncConflict.id < before)
        return list((await self.session.scalars(stmt)).all())

    async def get(self, conflict_id: uuid.UUID) -> CalendarSyncConflict | None:
        found: CalendarSyncConflict | None = await self.session.scalar(
            select(CalendarSyncConflict).where(self._own(), CalendarSyncConflict.id == conflict_id)
        )
        return found

    async def delete(self, conflict_id: uuid.UUID) -> bool:
        gone = await self.session.execute(
            delete(CalendarSyncConflict)
            .where(self._own(), CalendarSyncConflict.id == conflict_id)
            .returning(CalendarSyncConflict.id)
            .execution_options(synchronize_session=False)
        )
        return gone.first() is not None


class ConflictService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _repo(self, actor: Actor) -> ConflictRepository:
        person_only(actor)
        return ConflictRepository(self.session, actor.org_id, actor.principal.id)

    async def list(self, actor: Actor, params: PageParams) -> pagination.Page[CalendarSyncConflict]:
        repo = self._repo(actor)
        before = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await repo.page(before, params.limit + 1)
        return pagination.id_page(rows, params.limit, lambda c: c.id)

    async def get(self, actor: Actor, conflict_id: uuid.UUID) -> CalendarSyncConflict:
        found = await self._repo(actor).get(conflict_id)
        if found is None:
            raise conflict_not_found()
        return found

    async def dismiss(self, actor: Actor, conflict_id: uuid.UUID) -> None:
        if not await self._repo(actor).delete(conflict_id):
            raise conflict_not_found()
