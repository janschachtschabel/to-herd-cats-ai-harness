"""The organisation's accounts at calendar providers as an administrator sees them
(plan M10 task 13c, `calendar.manage`): whose (the person's id and name, task 17),
which provider, its state, why the last round failed (a code), when it is due and how
many links and conflicts it holds. Never content: no origin, provider login, calendar
name or event (an account's origins may name a private host, its remote calendars the
person's life)."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ScalarSelect, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.pagination import PageParams, decode_id_cursor
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class Overview:
    id: uuid.UUID
    user_id: uuid.UUID
    user_name: str
    provider: str
    state: str
    failures: int
    last_code: str | None
    next_sync_at: datetime
    links: int
    conflicts: int
    version: int


def _count(model: type[CalendarLink] | type[CalendarSyncConflict]) -> ScalarSelect[int]:
    return (
        select(func.count())
        .where(model.account_id == CalendarAccount.id)
        .correlate(CalendarAccount)
        .scalar_subquery()
    )


class OverviewRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def page(self, after: uuid.UUID | None, limit: int) -> list[Overview]:
        stmt = (
            select(CalendarAccount, User.name, _count(CalendarLink), _count(CalendarSyncConflict))
            .join(User, (User.id == CalendarAccount.user_id) & (User.org_id == self.org_id))
            .where(CalendarAccount.org_id == self.org_id)
            .order_by(CalendarAccount.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(CalendarAccount.id > after)
        return [
            Overview(
                a.id,
                a.user_id,
                name,
                a.provider,
                a.state,
                a.failures,
                a.last_code,
                a.next_sync_at,
                int(links),
                int(conflicts),
                a.version,
            )
            for a, name, links, conflicts in (await self.session.execute(stmt)).all()
        ]


class OverviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self, actor: Actor, params: PageParams) -> pagination.Page[Overview]:
        await require(self.session, actor, Action.CALENDAR_MANAGE)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await OverviewRepository(self.session, actor.org_id).page(after, params.limit + 1)
        return pagination.id_page(rows, params.limit, lambda o: o.id)
