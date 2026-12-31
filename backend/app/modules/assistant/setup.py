"""Setting the AI chat up (`agent.manage`; else 404 `assistant.not_found`): on or off, its
name, further instructions and what it may do per area (`areas.py`). It is on from the start
(Jan, 30 Dec 2026): as long as it has no row it stands at `DEFAULTS`, and somebody's first
chat (`first_use`) or the first saving makes the row (version 0 before it: 409
`assistant.version_conflict` when it was made meanwhile). It stands at level 4, so that the
areas alone say what it may do, and is never deleted: switched off (`paused`) it stays off
and its chats stay readable. Every change is audited by
the names of what changed, the instructions by their length."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.access_events import access_changed
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.principal import SystemRole
from app.modules.agents.models import MAX_LEVEL, Agent, AgentStatus
from app.modules.agents.repository import AgentRepository
from app.modules.assistant.areas import AREAS, DEFAULTS, Area, Mode, modes_of, with_modes
from app.modules.audit.recorder import record, record_system
from app.modules.users.repository import UserRepository

# What a first chat names it, in the language of the owner it answers to.
NAMES: Mapping[str, str] = {"de": "KI-Chat", "en": "AI chat"}


@dataclass(frozen=True, slots=True)
class Setup:
    agent: Agent | None  # None: nobody chatted or saved yet; it is on, at the defaults
    modes: dict[Area, Mode | None]

    @property
    def version(self) -> int:
        return self.agent.version if self.agent is not None else 0


def not_found() -> NotFound:
    return NotFound(code="assistant.not_found")


def _conflict(current: int) -> Conflict:
    return Conflict(code="assistant.version_conflict", details={"current_version": current})


class SetupService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, actor: Actor) -> Setup:
        await self._gate(actor)
        repo = AgentRepository(self.session, actor.org_id)
        agent = await repo.assistant()
        if agent is None:
            return Setup(None, dict(DEFAULTS))
        return Setup(agent, modes_of(await repo.tool_entries(agent.id)))

    async def set(
        self,
        actor: Actor,
        *,
        enabled: bool,
        name: str,
        instructions: str,
        areas: Mapping[Area, Mode],
        version: int,
    ) -> Setup:
        """`areas`: the areas to set; the others stay as they are."""
        await self._gate(actor)
        wrong = sorted(area for area, mode in areas.items() if mode not in AREAS[area].modes)
        if wrong:
            raise ValidationFailed(code="assistant.mode_invalid", details={"areas": wrong})
        repo = AgentRepository(self.session, actor.org_id)
        found = await repo.assistant()
        if found is None:
            if version != 0:
                raise _conflict(0)
            made = await _make(self.session, actor.org_id, actor.principal.id, name)
            if made is None:  # a first chat or another saving was faster
                raise _conflict(1)
            agent = made
            entries: dict[str, str] = with_modes({}, DEFAULTS)
        else:
            locked = await repo.get(found.id, lock=True)
            assert locked is not None  # never deleted
            agent = locked
            if agent.version != version:
                raise _conflict(agent.version)
            entries = await repo.tool_entries(agent.id)
        details: dict[str, object] = {}
        status = AgentStatus.ACTIVE if enabled else AgentStatus.PAUSED
        if agent.status != status or found is None:
            details["enabled"] = enabled
        if agent.name != name:
            details["name"] = name
        if agent.instructions != instructions:
            details["instructions_chars"] = len(instructions)
        renewed = with_modes(entries, areas)
        if renewed != entries or found is None:
            details["areas"] = {a.value: m.value for a, m in sorted(areas.items())}
            await repo.replace_tool_entries(agent.id, renewed)
        if details:
            agent.status, agent.name, agent.instructions = status, name, instructions
            agent.version += 1
            await self.session.flush()
            await record(self.session, actor, "assistant.set", "agent", agent.id, details)
            everyone = await UserRepository(self.session).active_ids(actor.org_id)
            await access_changed(self.session, actor, everyone, space_id=None)
        return Setup(agent, modes_of(renewed))

    async def _gate(self, actor: Actor) -> None:
        if not await can(self.session, actor, Action.AGENT_MANAGE):
            raise not_found()


async def first_use(session: AsyncSession, actor: Actor) -> Agent:
    """The assistant as somebody's first chat finds it: made active at the defaults, the
    longest-standing owner its responsible person; made meanwhile, the one that is there."""
    users = UserRepository(session)
    owners = await users.active_ids_with_roles(actor.org_id, {SystemRole.OWNER})
    responsible = owners[0] if owners else actor.principal.id
    name = NAMES.get(await users.locale_of(actor.org_id, responsible), NAMES["en"])
    agent = await _make(session, actor.org_id, responsible, name)
    repo = AgentRepository(session, actor.org_id)
    if agent is None:
        found = await repo.assistant()
        assert found is not None  # the unique index refused a second one; never deleted
        return found
    await repo.replace_tool_entries(agent.id, with_modes({}, DEFAULTS))
    agent.status, agent.version = AgentStatus.ACTIVE, 1
    await session.flush()
    areas = {area.value: mode.value for area, mode in sorted(DEFAULTS.items())}
    details: dict[str, object] = {"enabled": True, "areas": areas}
    await record_system(session, actor.org_id, "assistant.set", "agent", agent.id, details)
    return agent


async def _make(
    session: AsyncSession, org_id: uuid.UUID, responsible: uuid.UUID, name: str
) -> Agent | None:
    """The one assistant's row, off and without tools yet; None when there is one already."""
    agent = Agent(
        org_id=org_id,
        name=name,
        assistant=True,
        responsible_user_id=responsible,
        status=AgentStatus.PAUSED,
        instructions="",
        level=MAX_LEVEL,
        version=0,
    )
    try:
        async with session.begin_nested():
            session.add(agent)
            await session.flush()
    except IntegrityError:
        return None
    return agent
