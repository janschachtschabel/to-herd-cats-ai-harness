"""A person's chats with the assistant: each a DM alone with it, of which she has as many
as she likes (`Conversation.chat`, a key of its own), so a run there reads and writes as in
any DM alone with an agent (`agents/scope.py`, place `ALONE`). They are in no list of
direct messages. A chat's title is its first message's first line until she names it.
An organisation's first chat makes the assistant (`setup.first_use`): it is on until an
administrator switches it off (409 `assistant.off`).
Deleting one deletes its messages and runs for good (foreign keys), while a run is open
409 `assistant.chat_busy`. Whoever has no AI has no chats (404 `assistant.not_found`);
another person's answers like an unknown id (404 `assistant.chat_not_found`), an admin's
look into it goes the way of every DM (`messaging/inspect.py`)."""

import hashlib
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.errors import Conflict, NotFound
from app.core.pagination import Page, PageParams
from app.core.principal import PrincipalType, SystemRole
from app.modules.agents.models import Agent, AgentStatus
from app.modules.agents.repository import AgentRepository
from app.modules.ai.effective import effective_assignment
from app.modules.assistant.areas import DEFAULTS, Area, Mode, modes_of
from app.modules.assistant.repository import ChatRepository
from app.modules.assistant.setup import first_use, not_found
from app.modules.messaging.dms import DmEntry, DmService, Opened
from app.modules.messaging.models import Conversation


@dataclass(frozen=True, slots=True)
class Standing:
    available: bool
    can_set_up: bool
    agent: Agent | None  # None: nobody chatted yet
    modes: dict[Area, Mode | None]
    without_tools: bool  # her model can use none of the areas


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.dms = DmService(session)

    async def standing(self, actor: Actor) -> Standing:
        """Whether she may chat now, or set the chat up, and what it may do."""
        manages = await can(self.session, actor, Action.AGENT_MANAGE)
        uses = await _uses(self.session, actor)
        if not (uses or manages):
            raise not_found()
        own = await effective_assignment(self.session, actor.org_id, actor.principal.id)
        bare = own is not None and not own.supports_tools
        repo = AgentRepository(self.session, actor.org_id)
        agent = await repo.assistant()
        if agent is None:
            return Standing(uses, manages, None, dict(DEFAULTS), bare)
        modes = modes_of(await repo.tool_entries(agent.id))
        available = uses and agent.status == AgentStatus.ACTIVE
        return Standing(available, manages, agent, modes, bare)

    async def list(self, actor: Actor, params: PageParams) -> Page[DmEntry]:
        """Her chats, the most recently active first; also while the chat is off."""
        await self._gate(actor)
        return await self.dms.list(actor, params, chats=True)

    async def open(self, actor: Actor) -> Opened:
        await self._gate(actor)
        agent = await AgentRepository(self.session, actor.org_id).assistant()
        if agent is None:
            agent = await first_use(self.session, actor)
        if agent.status != AgentStatus.ACTIVE:
            raise Conflict(code="assistant.off")
        key = hashlib.sha256(f"chat:{uuid.uuid4()}".encode()).hexdigest()
        return await self.dms.make(
            actor, key, {actor.principal.id}, [agent.id], {"chat": True, "title": None}
        )

    async def rename(
        self, actor: Actor, chat_id: uuid.UUID, title: str, version: int
    ) -> Conversation:
        chat = await self._own(actor, chat_id)
        if chat.version != version:
            raise Conflict(
                code="assistant.chat_version_conflict", details={"current_version": chat.version}
            )
        if chat.title != title:
            chat.title = title
            chat.version += 1
            await self.session.flush()
        return chat

    async def delete(self, actor: Actor, chat_id: uuid.UUID) -> None:
        chat = await self._own(actor, chat_id)
        repo = ChatRepository(self.session, actor)
        if await repo.busy(chat.id):
            raise Conflict(code="assistant.chat_busy")
        await repo.delete(chat)

    async def _own(self, actor: Actor, chat_id: uuid.UUID) -> Conversation:
        """Her chat, its row held (as a message of hers holds it)."""
        await self._gate(actor)
        chat = await ChatRepository(self.session, actor).own(chat_id)
        if chat is None:
            raise NotFound(code="assistant.chat_not_found")
        return chat

    async def _gate(self, actor: Actor) -> None:
        if not await _uses(self.session, actor):
            raise not_found()


async def _uses(session: AsyncSession, actor: Actor) -> bool:
    person = actor.principal.type == PrincipalType.USER and actor.system_role != SystemRole.GUEST
    return person and await can(session, actor, Action.AI_USE)
