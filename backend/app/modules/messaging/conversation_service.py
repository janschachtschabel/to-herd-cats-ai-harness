"""Conversations as a whole: one read as its reader may (`ConversationReader`), and as
she is shown it (`ConversationView`). Their messages are `service.py`."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.messaging.dm_repository import DmRepository, InspectionNote, Participant
from app.modules.messaging.models import Conversation, ConversationKind
from app.modules.messaging.visibility import ConversationReader


@dataclass(frozen=True, slots=True)
class ConversationView:
    """A conversation as its reader is shown it; a DM with its people and with every
    admin inspection of it (transparency towards the participants, spec 5.5)."""

    conversation: Conversation
    can_post: bool
    participants: list[Participant]
    inspections: list[InspectionNote]


class ConversationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.reader = ConversationReader(session)

    async def get(self, actor: Actor, conversation_id: uuid.UUID) -> Conversation:
        return await self.reader.readable(actor, conversation_id)

    async def can_post(self, actor: Actor, conversation: Conversation) -> bool:
        """For display; writes check again (`ConversationReader.require_post`)."""
        return await self.reader.can_post(actor, conversation)

    async def view(self, actor: Actor, conversation: Conversation) -> ConversationView:
        """For a conversation the actor has read (`get`)."""
        can_post = await self.reader.can_post(actor, conversation)
        if conversation.kind != ConversationKind.DM:
            return ConversationView(conversation, can_post, [], [])
        repo = DmRepository(self.session, self.reader.scope(actor))
        people = await repo.participants([conversation.id])
        inspections = await repo.inspections(conversation.id)
        return ConversationView(conversation, can_post, people[conversation.id], inspections)
