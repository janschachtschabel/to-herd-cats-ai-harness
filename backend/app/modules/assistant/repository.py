"""SQL of a person's chats with the assistant."""

import uuid

from sqlalchemy import ColumnElement, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.agents.run_models import Run, RunState
from app.modules.messaging.models import Conversation, ConversationParticipant

_OPEN = (RunState.QUEUED, RunState.RUNNING, RunState.WAITING)


class ChatRepository:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        self.session, self.actor = session, actor

    def _hers(self) -> tuple[ColumnElement[bool], ...]:
        """The actor's chats."""
        takes_part = exists().where(
            ConversationParticipant.conversation_id == Conversation.id,
            ConversationParticipant.principal_type == self.actor.principal.type,
            ConversationParticipant.principal_id == self.actor.principal.id,
        )
        return (Conversation.org_id == self.actor.org_id, Conversation.chat.is_(True), takes_part)

    async def any(self) -> bool:
        stmt = select(exists(select(Conversation.id).where(*self._hers())))
        return bool(await self.session.scalar(stmt))

    async def own(self, chat_id: uuid.UUID) -> Conversation | None:
        """The chat, locked, if it is the actor's."""
        stmt = (
            select(Conversation)
            .where(
                *self._hers(),
                Conversation.id == chat_id,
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
