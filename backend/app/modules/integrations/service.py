"""The organisation's integration switches (plan M11 decision 5), read with `drive.manage`
or `mail.manage` and set each with its own right (an admin without `mail.manage` never
turns the mail switch; a change naming a switch she may not set changes nothing),
audited when they change, at the row's `version` (409
`integrations.settings_version_conflict`). A switch left out stays. Turning a switch
tells every active person (`access.changed`), so their clients reload their rights
(`drive.connect`, `mail.connect`). Off means no new connection, and existing Drive
connections and mailboxes rest (`paused` with `switch_off`, `drive/ending.py`,
`mail/ending.py`); on again resumes only those the switch paused. The keys of connected
Obsidian vaults end with their switch for good (`obsidian/ending.py`)."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.access_events import access_changed
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, Forbidden
from app.modules.audit.recorder import changes, record, snapshot
from app.modules.drive import ending as drive_ending
from app.modules.drive.models import PauseCode
from app.modules.integrations.models import IntegrationSetting
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.mail import ending as mail_ending
from app.modules.mail.models import PauseCode as MailPause
from app.modules.obsidian.ending import end_all_connections
from app.modules.users.repository import UserRepository

# Each switch and the right that sets it.
FIELDS: dict[str, Action] = {
    "drive_enabled": Action.DRIVE_MANAGE,
    "mail_enabled": Action.MAIL_MANAGE,
    "obsidian_enabled": Action.OBSIDIAN_MANAGE,
}


@dataclass(frozen=True, slots=True)
class IntegrationSettings:
    drive_enabled: bool
    mail_enabled: bool
    obsidian_enabled: bool
    version: int


class IntegrationSettingsService:
    def __init__(self, session: AsyncSession, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session, self.clock = session, clock

    async def get(self, actor: Actor) -> IntegrationSettings:
        if not any([await can(self.session, actor, right) for right in FIELDS.values()]):
            raise Forbidden(code="auth.permission_denied")
        row = await IntegrationSettingRepository(self.session, actor.org_id).get()
        if row is None:
            return IntegrationSettings(False, False, False, 1)
        return _settings(row)

    async def set(self, actor: Actor, values: dict[str, bool], version: int) -> IntegrationSettings:
        """`values`: the switches to set (of `FIELDS`); the others stay. Each named
        switch needs its own right, all before anything is written."""
        for name in values:
            await require(self.session, actor, FIELDS[name])
        if not values:
            await self.get(actor)  # an empty change still needs one of the rights
        row = await IntegrationSettingRepository(self.session, actor.org_id).lock()
        if row.version != version:
            raise Conflict(
                code="integrations.settings_version_conflict",
                details={"current_version": row.version},
            )
        before = snapshot(row, tuple(FIELDS))
        for name, value in values.items():
            setattr(row, name, value)
        changed = changes(before, row)
        if changed:
            row.version += 1
            await self.session.flush()
            await record(
                self.session,
                actor,
                "integrations.settings_set",
                "organization",
                actor.org_id,
                changed,
            )
            if "drive_enabled" in changed:  # connections rest while it is off
                if row.drive_enabled:
                    await drive_ending.resume_switch(self.session, actor)
                else:
                    await drive_ending.pause(self.session, actor, PauseCode.SWITCH_OFF)
            if "mail_enabled" in changed:  # mailboxes rest while it is off
                if row.mail_enabled:
                    await mail_ending.resume_switch(self.session, actor)
                else:
                    await mail_ending.pause(self.session, actor, MailPause.SWITCH_OFF)
            if "obsidian_enabled" in changed and not row.obsidian_enabled:
                await end_all_connections(self.session, actor, self.clock.now())
            everyone = await UserRepository(self.session).active_ids(actor.org_id)
            await access_changed(self.session, actor, everyone, space_id=None)
        return _settings(row)


def _settings(row: IntegrationSetting) -> IntegrationSettings:
    return IntegrationSettings(
        row.drive_enabled, row.mail_enabled, row.obsidian_enabled, row.version
    )
