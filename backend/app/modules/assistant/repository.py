"""SQL of a person's chats with the assistant."""

import uuid

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.agents.run_models import Run, RunState
from app.modules.messaging.models import Conversation, ConversationParticipant

_OPEN = (RunState.QUEUED, RunState.RUNNING, RunState.WAITING)


class ChatRepository:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        self.session, self.actor = session, actor

    async def own(self, chat_id: uuid.UUID) -> Conversation | None:
        """The chat, locked, if it is the actor's."""
        hers = exists().where(
            ConversationParticipant.conversation_id == Conversation.id,
            ConversationParticipant.principal_type == self.actor.principal.type,
            ConversationParticipant.principal_id == self.actor.principal.id,
        )
        stmt = (
            select(Conversation)
            .where(
                Conversation.org_id == self.actor.org_id,
                Conversation.id == chat_id,
                Conversation.chat,
                hers,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)

    async def busy(self, chat_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(
                Run.org_id == self.actor.org_id,
                Run.conversation_id == chat_id,
                Run.state.in_(_OPEN),
            )
        )
        return bool(await self.session.scalar(stmt))

    async def delete(self, chat: Conversation) -> None:
        """The chat with everything that hangs on it (foreign keys)."""
        await self.session.delete(chat)
        await self.session.flush()
