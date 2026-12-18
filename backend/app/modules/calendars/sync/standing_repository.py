"""Pausing and resuming a whole organisation's or a person's linked calendars, and whether
she may sync (`standing.py`, plan M10 task 13c, I15); the part of `AccountRepository`
that judges standing rather than her own rows."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, case, exists, func, literal, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.models import CalendarSetting
from app.modules.calendars.sync.models import MAX_FAILURES, AccountState, CalendarAccount
from app.modules.users.models import User

SYNCING = (AccountState.ACTIVE, AccountState.FAILING)
# `last_code` of an account its person paused (`AccountService.set_paused`): neither the
# switch nor her standing resumes it.
PAUSED_BY_PERSON = "calendar_sync.paused_by_person"


class StandingRepository:
    """Inherited by `AccountRepository`, which sets `session` and `org_id`."""

    session: AsyncSession
    org_id: uuid.UUID

    async def pause(self, user_id: uuid.UUID | None = None) -> int:
        """Every syncing account of the organisation (or of `user_id`) paused; how many.
        One refused or paused already keeps its state."""
        stmt = (
            update(CalendarAccount)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.state.in_(SYNCING),
            )
            .values(
                state=AccountState.PAUSED,
                version=CalendarAccount.version + 1,
                leased_until=None,  # a round begun before is lost (`changing.py`)
            )
            .returning(CalendarAccount.id)
            .execution_options(synchronize_session=False)
        )
        if user_id is not None:
            stmt = stmt.where(CalendarAccount.user_id == user_id)
        return len((await self.session.execute(stmt)).all())

    async def resume(self, now: datetime, user_id: uuid.UUID | None = None) -> int:
        """Every paused account of the organisation (or of `user_id`) whose person may
        sync again (active, no guest) resumed, due at once (never before its
        `not_before`), its lease let go; `failing` again when it had failed five times;
        how many. One its person paused herself stays paused (`PAUSED_BY_PERSON`)."""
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
                CalendarAccount.last_code.is_distinct_from(PAUSED_BY_PERSON),
                person,
            )
            .values(
                state=state,
                next_sync_at=at,
                version=CalendarAccount.version + 1,
                leased_until=None,
            )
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
