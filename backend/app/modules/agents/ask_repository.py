"""The SQL of the questions a chat asked AI members (`run_ask`, `question_reads`;
`toolbox/asking_agents.py`, `told.py`)."""

import uuid
from collections.abc import Collection

from sqlalchemy import ColumnElement, Integer, Text, cast, delete, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONPATH
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.ask_models import QuestionReads, RunAsk
from app.modules.agents.run_models import EventKind, Run, RunEvent
from app.modules.messaging.models import Message


def unanswered() -> ColumnElement[bool]:
    """Of a `run_ask` in the statement: its call has no result yet. One that has (it timed
    out) waits for nothing: its run waits for another."""
    answered = select(RunEvent.id).where(
        RunEvent.run_id == RunAsk.run_id,
        RunEvent.kind == EventKind.TOOL_CALL,
        cast(RunEvent.content["step"].astext, Integer) == RunAsk.step,
        RunEvent.content["call_id"].astext == RunAsk.call_id,
    )
    return ~answered.correlate(RunAsk).exists()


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

    async def add(self, ask: RunAsk, behind: QuestionReads) -> None:
        self.session.add_all([ask, behind])
        await self.session.flush()

    async def question_reads(self, message_ids: Collection[uuid.UUID]) -> list[QuestionReads]:
        """What stood behind those of the messages that are a chat's question, and behind
        every question that was noted there in turn, however long the chain."""
        asked = literal(sorted(message_ids), ARRAY(PG_UUID(as_uuid=True)))
        reached = select(func.unnest(asked).label("id")).cte("reached", recursive=True)
        path = cast("$.read.told[*]", JSONPATH)
        noted = func.jsonb_path_query(QuestionReads.reads, path).op("#>>")(cast([], ARRAY(Text)))
        behind = select(cast(noted, PG_UUID(as_uuid=True))).where(
            QuestionReads.org_id == self.org_id, QuestionReads.message_id == reached.c.id
        )
        stmt = select(QuestionReads).where(
            QuestionReads.org_id == self.org_id,
            QuestionReads.message_id.in_(select(reached.union(behind).c.id)),
        )
        return list(await self.session.scalars(stmt))

    async def questions(self, message_ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """Those of the messages that are a chat's question."""
        stmt = select(QuestionReads.message_id).where(
            QuestionReads.org_id == self.org_id, QuestionReads.message_id.in_(message_ids)
        )
        return set(await self.session.scalars(stmt))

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
