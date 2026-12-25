"""Questions a chat asked AI members (`run_ask`, `toolbox/asking_agents.py`): the SQL,
and `settle_due`, which the run loop calls right before it ends the waiting runs whose
time ran out (`control.sweep_waiting`): a run that waits for an answer goes on when the
asked run ended, waits for a person itself, is gone, or the time is up. The call then
runs again and says which it was; no such run ever ends for having waited."""

import uuid
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.models_base import utcnow
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.control import resume_waiting
from app.modules.agents.run_models import Run, RunState
from app.modules.messaging.models import Message

BATCH = 50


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


async def _due(session: AsyncSession, now: datetime) -> list[tuple[uuid.UUID, uuid.UUID]]:
    """(organisation, run) of the waiting runs whose question is settled, across
    organisations (the worker's); rows somebody else holds are passed over."""
    asked = aliased(Run)
    stmt = (
        select(Run.org_id, Run.id)
        .join(RunAsk, RunAsk.run_id == Run.id)
        .outerjoin(asked, asked.id == RunAsk.asked_run_id)
        .where(
            Run.state == RunState.WAITING,
            or_(
                asked.id.is_(None),
                asked.state.in_([RunState.DONE, RunState.WAITING]),
                RunAsk.expires_at <= now,
            ),
        )
        .order_by(RunAsk.created_at, Run.id)
        .limit(BATCH)
        .with_for_update(of=Run, skip_locked=True)
    )
    return [(org_id, run_id) for org_id, run_id in (await session.execute(stmt)).all()]


async def settle_due(session: AsyncSession) -> int:
    """Let the runs go on whose question is settled (the caller commits); how many."""
    due = await _due(session, utcnow())
    for org_id, run_id in due:
        await resume_waiting(session, org_id, run_id)
    return len(due)
