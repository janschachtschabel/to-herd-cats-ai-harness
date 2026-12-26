"""The SQL of the questions a chat asked AI members (`run_ask`, `toolbox/asking_agents.py`)."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.ask_models import RunAsk
from app.modules.agents.run_models import Run
from app.modules.messaging.models import Message


class AskRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def of_call(self, run_id: uuid.UUID, step: int, call_id: str) -> RunAsk | None:
        stmt = select(RunAsk).where(
            RunAsk.org_id == self.org_id,
            RunAsk.run_id == run_id,
            RunAsk.step == step,
            RunAsk.call_id == call_id,
        )
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def add(self, ask: RunAsk) -> None:
        self.session.add(ask)
        await self.session.flush()

    async def close(self, ask: RunAsk) -> None:
        await self.session.delete(ask)
        await self.session.flush()

    async def end(self, run_id: uuid.UUID) -> None:
        """The asking run ended (`closing.close`): nobody comes back for an answer."""
        stmt = delete(RunAsk).where(RunAsk.org_id == self.org_id, RunAsk.run_id == run_id)
        await self.session.execute(stmt)

    async def run(self, run_id: uuid.UUID) -> Run | None:
        stmt = select(Run).where(Run.org_id == self.org_id, Run.id == run_id)
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def answer(self, run: Run) -> Message | None:
        """The run's answer (its `client_id` is the run), unless it was deleted."""
        stmt = select(Message).where(
            Message.org_id == self.org_id,
            Message.conversation_id == run.conversation_id,
            Message.client_id == run.id,
            Message.run_id == run.id,
            Message.deleted_at.is_(None),
        )
        return await self.session.scalar(stmt)
