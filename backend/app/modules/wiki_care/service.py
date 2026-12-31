"""An agent that keeps a space's wiki, after Andrej Karpathy's pattern: sources nobody
rewrites, a wiki the model writes, a page of rules that says how (design
`2026-12-30-okf-und-ki-wikis-design.md`, part B).

Nothing here works by itself: setting it up puts together what there is, and all of it
stays visible and changeable where it always is. One limit holds whatever becomes of it
(`guard.py`): what people wrote, the sources and the rules the agent changes by proposals.

- **The agent**: in one's own space a personal agent (`agent.create_personal`), elsewhere
  one of the organisation (`agent.manage` and `space.manage`, as a member of the space),
  which becomes an editor there and reads no other space. It uses the caller's own model.
  Of the writing tools it gets those for pages alone (`WRITES`): it works unasked on what
  others put into the space. Its managers may open more.
- **How it works**: `write` gives it level 3, lets it work on its own and the space take
  direct changes from agents; `propose` leaves level 2 and the space's rule.
- **Four pages** (`texts.py`) in the caller's language: rules, index, log, sources. One
  that is there with that title, in either language, is taken; one locked for AI is
  refused (409 `wiki_care.page_locked`).
- **Three automations** of the caller in her DM with the agent: a page changed, a file
  uploaded, a weekly check, which an import brings forward (`handlers.py`). They run with
  her rights and on her budget. The pages made wake the agent for the first time; where all
  were there, the check begins at once.

At most one agent keeps a space (409 `wiki_care.taken`). One that rests, left the space or
has no task there of a person who still acts (`_owners`) is replaced, and its tasks end.
Everything is made in one transaction or not at all; what refuses it (a limit of agents or
automations) says so by its own code."""

import re
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.errors import Conflict, Forbidden
from app.core.permissions import SpaceRole
from app.core.principal import PrincipalType
from app.modules.agents.grants import GrantService
from app.modules.agents.models import MAX_NAME_CHARS, Agent, AgentStatus
from app.modules.agents.personal import may_manage, note_admin_access
from app.modules.agents.repository import AgentRepository
from app.modules.agents.schemas import AgentCreate
from app.modules.agents.service import AgentService
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import Effect, Grant
from app.modules.ai.access import ai_not_found
from app.modules.ai.effective import Effective, effective_assignment
from app.modules.audit.recorder import record
from app.modules.automations.control import AutomationControl
from app.modules.automations.models import EventType
from app.modules.automations.schemas import AutomationCreate, DmPlaceIn, EventIn, RecurringIn
from app.modules.automations.service import AutomationService
from app.modules.automations.standing import person_reads
from app.modules.spaces.models import AgentWritePolicy, Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository
from app.modules.spaces.schemas import SpaceUpdate
from app.modules.spaces.service import SpaceService
from app.modules.users.repository import UserRepository
from app.modules.wiki.service import PageService
from app.modules.wiki.space_files_repository import SpaceFilesRepository
from app.modules.wiki.visibility import PageReader
from app.modules.wiki_care import texts
from app.modules.wiki_care.repository import CareRepository
from app.modules.wiki_care.schemas import CareMode, CareOut, CarePageOut, CarerOut, Obstacle

WRITING_LEVEL = 3  # `create_page`, `update_page`
QUIET_SECONDS = 15 * 60  # what is written meanwhile is taken in at once
WRITES = frozenset(
    {"create_page", "update_page", "propose_new_page", "propose_page_change", "update_memory"}
)
WEEKLY = "0 6 * * 1"
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


class CareService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, actor: Actor, space_id: uuid.UUID) -> CareOut:
        """For whoever reads the space and uses AI (else 404 `ai.not_found`)."""
        space, own = await self._reached(actor, space_id)
        agent = await CareRepository(self.session, actor.org_id).agent_of(space_id)
        if agent is not None:
            await note_admin_access(self.session, actor, [agent])
        return CareOut(
            carer=await self._shown(actor, space, agent) if agent is not None else None,
            obstacle=await self._obstacle(actor, space, own),
            personal=space.kind == SpaceKind.PERSONAL,
            sources=await self._page(actor, space_id, texts.Part.SOURCES),
            rules=await self._page(actor, space_id, texts.Part.RULES),
        )

    async def set_up(self, actor: Actor, space_id: uuid.UUID, mode: CareMode) -> CareOut:
        space, own = await self._reached(actor, space_id)
        obstacle = await self._obstacle(actor, space, own)
        if obstacle == Obstacle.NOT_ALLOWED:
            raise Forbidden(code="wiki_care.not_allowed")
        if obstacle is not None:
            raise Conflict(code=f"wiki_care.{obstacle.value}")
        # The space's row first: two at once make one agent.
        held = await SpaceRepository(self.session).get_for_update(actor.org_id, space_id)
        assert held is not None  # read above
        repo = CareRepository(self.session, actor.org_id)
        there = await repo.agent_of(space_id)
        if there is not None and await self._owners(actor, there, space_id):
            raise Conflict(code="wiki_care.taken")
        person = await UserRepository(self.session).get_current(actor.org_id, actor.principal.id)
        assert person is not None  # a person: `_obstacle`
        words = texts.of(str(person.locale))
        found = {part: await self._found(actor, space_id, part, words) for part in texts.Part}
        pages = {
            part: page or await self._make_page(actor, space_id, part, words)
            for part, page in found.items()
        }
        agent = await self._agent(actor, held, own, mode, words, pages)
        await repo.put(space_id, agent.id)
        if there is not None:
            await self._end_tasks(actor, there, space_id)
        weekly = await self._tasks(actor, agent, space_id, words, person.time_zone or "UTC")
        if all(found.values()):
            await AutomationControl(self.session).run_now(actor, weekly)
        if mode == CareMode.WRITE and held.agent_write_policy != AgentWritePolicy.DIRECT:
            change = SpaceUpdate(agent_write_policy=AgentWritePolicy.DIRECT)
            await SpaceService(self.session).update(actor, space_id, change, held.version)
        details = {"agent_id": str(agent.id), "mode": mode.value}
        await record(self.session, actor, "wiki_care.set_up", "space", space_id, details)
        return await self.get(actor, space_id)

    async def _reached(self, actor: Actor, space_id: uuid.UUID) -> tuple[Space, Effective]:
        await require(self.session, actor, Action.SPACE_READ, space_id)
        own = None
        if await can(self.session, actor, Action.AI_USE):
            own = await effective_assignment(self.session, actor.org_id, actor.principal.id)
        if own is None:
            raise ai_not_found()
        return await SpaceService(self.session).get(actor, space_id), own

    async def _obstacle(self, actor: Actor, space: Space, own: Effective) -> Obstacle | None:
        if not await self._may(actor, space):
            return Obstacle.NOT_ALLOWED
        if not await person_reads(self.session, actor, space.id):  # never by admin power
            return Obstacle.NOT_MEMBER
        if await PageReader(self.session).repo(actor).closed_to_ai(space.id, own.location):
            return Obstacle.SPACE_CLOSED
        return None if own.supports_tools else Obstacle.NO_TOOLS

    async def _may(self, actor: Actor, space: Space) -> bool:
        if actor.principal.type != PrincipalType.USER:
            return False
        if space.kind == SpaceKind.PERSONAL:
            mine = space.owner_user_id == actor.principal.id
            return mine and await can(self.session, actor, Action.AGENT_CREATE_PERSONAL)
        return await can(self.session, actor, Action.AGENT_MANAGE) and await can(
            self.session, actor, Action.SPACE_MANAGE, space.id
        )

    async def _page(
        self, actor: Actor, space_id: uuid.UUID, part: texts.Part
    ) -> CarePageOut | None:
        person = await UserRepository(self.session).get_current(actor.org_id, actor.principal.id)
        words = texts.of(str(person.locale) if person is not None else "de")
        there = await SpaceFilesRepository(self.session).top_page(
            actor.org_id, space_id, words.titles[part], texts.titles(part)
        )
        return CarePageOut(id=there.id, title=there.title) if there is not None else None

    async def _shown(self, actor: Actor, space: Space, agent: Agent) -> CarerOut:
        owners = await self._owners(actor, agent, space.id)
        writes = (
            space.agent_write_policy == AgentWritePolicy.DIRECT
            and agent.level >= WRITING_LEVEL
            and agent.autonomous
        )
        return CarerOut(
            agent_id=agent.id,
            name=agent.name,
            active=bool(owners),
            mode=CareMode.WRITE if writes else CareMode.PROPOSE,
            manageable=await may_manage(self.session, actor, agent),
            yours=actor.principal.id in owners,
        )

    async def _owners(self, actor: Actor, agent: Agent, space_id: uuid.UUID) -> set[uuid.UUID]:
        """Whose tasks have the agent keep the space now; nobody's: it rests."""
        members = await AgentRepository(self.session, actor.org_id).member_space_ids(agent.id)
        if agent.status != AgentStatus.ACTIVE or space_id not in members:
            return set()
        return await CareRepository(self.session, actor.org_id).owners(agent.id, space_id)

    # --- what is made ---------------------------------------------------------------

    async def _found(
        self, actor: Actor, space_id: uuid.UUID, part: texts.Part, words: texts.Words
    ) -> uuid.UUID | None:
        there = await SpaceFilesRepository(self.session).top_page(
            actor.org_id, space_id, words.titles[part], texts.titles(part)
        )
        if there is not None and there.no_ai:
            raise Conflict(code="wiki_care.page_locked", details={"title": there.title})
        return there.id if there is not None else None

    async def _make_page(
        self, actor: Actor, space_id: uuid.UUID, part: texts.Part, words: texts.Words
    ) -> uuid.UUID:
        page = await PageService(self.session).create(
            actor, space_id, None, words.titles[part], words.pages[part], publish=True
        )
        return page.id

    async def _agent(
        self,
        actor: Actor,
        space: Space,
        own: Effective,
        mode: CareMode,
        words: texts.Words,
        pages: dict[texts.Part, uuid.UUID],
    ) -> Agent:
        personal = space.kind == SpaceKind.PERSONAL
        name = words.name if personal else _CONTROL.sub(" ", f"{words.name} {space.name}")
        writes = mode == CareMode.WRITE
        agent = await AgentService(self.session).create(
            actor,
            AgentCreate(
                name=name[:MAX_NAME_CHARS],
                intro=words.intro,
                instructions=words.instructions(space.id, pages),
                personal=personal,
                connection_id=own.connection_id,
                model=own.model,
                responsible_user_id=actor.principal.id,
                status=AgentStatus.ACTIVE,
                level=WRITING_LEVEL if writes else 2,
                reads_open_spaces=False,
                autonomous=writes,
            ),
        )
        blocked = {
            name: Grant.BLOCK
            for name, spec in CATALOG.items()
            if spec.effect != Effect.READ and not spec.explicit and name not in WRITES
        }
        await GrantService(self.session).set(actor, agent.id, blocked, agent.version)
        if not personal:
            await SpaceService(self.session).set_member(
                actor, space.id, PrincipalType.AGENT, agent.id, SpaceRole.EDITOR
            )
        return agent

    async def _end_tasks(self, actor: Actor, agent: Agent, space_id: uuid.UUID) -> None:
        """The tasks of the agent that kept the space before, which rests; what it does
        besides stays."""
        control = AutomationControl(self.session)
        for automation in await CareRepository(self.session, actor.org_id).tasks(
            agent.id, space_id
        ):
            await control.delete(actor, automation.id, automation.version)

    async def _tasks(
        self, actor: Actor, agent: Agent, space_id: uuid.UUID, words: texts.Words, zone: str
    ) -> uuid.UUID:
        """The three tasks; the weekly one's id."""
        tasks: list[tuple[str, EventIn | RecurringIn]] = [
            (
                words.tasks[event],
                EventIn(
                    kind="event",
                    event_type=event,
                    quiet_seconds=QUIET_SECONDS,
                    watch_space_id=space_id,
                ),
            )
            for event in (EventType.PAGE_CHANGED, EventType.ATTACHMENT_UPLOADED)
        ]
        tasks.append((words.weekly, RecurringIn(kind="recurring", cron=WEEKLY, time_zone=zone)))
        automations = AutomationService(self.session)
        for instruction, schedule in tasks:
            made = await automations.create(
                actor,
                AutomationCreate(
                    agent_id=agent.id,
                    place=DmPlaceIn(type="dm"),
                    instruction=instruction,
                    schedule=schedule,
                ),
            )
        return made.row.automation.id
