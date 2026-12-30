"""The organisation's whiteboard switch, set with `board.manage` (audited). Off, every board
answers as if there were none, for people and AI members alike; nothing is deleted."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.access_events import access_changed
from app.core.errors import Conflict
from app.modules.audit.recorder import changes, record, snapshot
from app.modules.boards.switch_repository import BoardSwitchRepository
from app.modules.users.repository import UserRepository


@dataclass(frozen=True, slots=True)
class BoardSettings:
    enabled: bool
    version: int


class BoardSwitchService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, actor: Actor) -> BoardSettings:
        await require(self.session, actor, Action.BOARD_MANAGE)
        row = await BoardSwitchRepository(self.session, actor.org_id).get()
        return BoardSettings(True, 1) if row is None else BoardSettings(row.enabled, row.version)

    async def set(self, actor: Actor, enabled: bool, version: int) -> BoardSettings:
        await require(self.session, actor, Action.BOARD_MANAGE)
        row = await BoardSwitchRepository(self.session, actor.org_id).lock()
        if row.version != version:
            raise Conflict(
                code="board.settings_version_conflict", details={"current_version": row.version}
            )
        before = snapshot(row, ("enabled",))
        row.enabled = enabled
        if changed := changes(before, row):
            row.version += 1
            await self.session.flush()
            await record(
                self.session, actor, "board.settings_set", "organization", actor.org_id, changed
            )
            everyone = await UserRepository(self.session).active_ids(actor.org_id)
            await access_changed(self.session, actor, everyone, space_id=None)
        return BoardSettings(row.enabled, row.version)
