"""The organisation's calendar switches (plan M10 decision 2), read and set with
`calendar.manage` (admins; everyone else 403), audited when they change: the sync
switch gives `calendar.sync` to every active person but guests. The row's `version`
guards every change (409 `calendar.settings_version_conflict`). Turning a switch tells
every active person (`access.changed`), so their clients reload their rights. The
feeds switch gives `calendar.feed` likewise (task 8a); switching it off ends every
live feed, audited once with the count (`feed_ending.end_all_feeds`), so no token
comes back with the switch (plan M10 decision 11). Switching sync off pauses every
syncing account, on again resumes them (`sync/standing.py`, task 13c)."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.access_events import access_changed
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict
from app.modules.audit.recorder import changes, record, snapshot
from app.modules.calendars.feed_ending import end_all_feeds
from app.modules.calendars.setting_repository import CalendarSettingRepository
from app.modules.calendars.sync import standing
from app.modules.users.repository import UserRepository

FIELDS = ("sync_enabled", "feeds_enabled")


@dataclass(frozen=True, slots=True)
class CalendarSettings:
    sync_enabled: bool
    feeds_enabled: bool
    version: int


class CalendarSettingsService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock

    async def get(self, actor: Actor) -> CalendarSettings:
        await require(self.session, actor, Action.CALENDAR_MANAGE)
        row = await CalendarSettingRepository(self.session, actor.org_id).get()
        if row is None:
            return CalendarSettings(False, False, 1)
        return CalendarSettings(row.sync_enabled, row.feeds_enabled, row.version)

    async def set(self, actor: Actor, values: dict[str, bool], version: int) -> CalendarSettings:
        """`values`: the switches to set (of `FIELDS`); the others stay."""
        await require(self.session, actor, Action.CALENDAR_MANAGE)
        row = await CalendarSettingRepository(self.session, actor.org_id).lock()
        if row.version != version:
            raise Conflict(
                code="calendar.settings_version_conflict",
                details={"current_version": row.version},
            )
        before = snapshot(row, FIELDS)
        for name in FIELDS:
            if name in values:
                setattr(row, name, values[name])
        changed = changes(before, row)
        if changed:
            row.version += 1
            await self.session.flush()
            await record(
                self.session, actor, "calendar.settings_set", "organization", actor.org_id, changed
            )
            if before["feeds_enabled"] and not row.feeds_enabled:
                await end_all_feeds(self.session, actor, self.clock.now())
            if before["sync_enabled"] != row.sync_enabled:  # nothing deleted (task 13c)
                if row.sync_enabled:
                    await standing.resume_all(self.session, actor, self.clock.now())
                else:
                    await standing.pause_all(self.session, actor)
            everyone = await UserRepository(self.session).active_ids(actor.org_id)
            await access_changed(self.session, actor, everyone, space_id=None)
        return CalendarSettings(row.sync_enabled, row.feeds_enabled, row.version)
