"""The SQL of `mcp_call` (plan M8 decision 6) and of the runs a token began."""

import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import locked_batch
from app.modules.agents.run_models import Run
from app.modules.mcp_tools.models import McpCall
from app.modules.messaging.models import Message


class McpCallRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, call: McpCall) -> None:
        self.session.add(call)
        await self.session.flush()

    async def page(
        self, token_id: uuid.UUID, before: uuid.UUID | None, limit: int
    ) -> list[McpCall]:
        """The token's calls, newest first."""
        stmt = select(McpCall).where(McpCall.org_id == self.org_id, McpCall.token_id == token_id)
        if before is not None:
            stmt = stmt.where(McpCall.id < before)
        stmt = stmt.order_by(McpCall.id.desc()).limit(limit)
        return list((await self.session.scalars(stmt)).all())


class TokenRunRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def begun_by(
        self, token_id: uuid.UUID, user_id: uuid.UUID, run_id: uuid.UUID
    ) -> Run | None:
        """The run, if a call through this very token of the person's began it."""
        stmt = select(Run).where(
            Run.org_id == self.org_id,
            Run.id == run_id,
            Run.token_id == token_id,
            Run.user_id == user_id,
        )
        return await self.session.scalar(stmt)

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


async def delete_calls_before(session: AsyncSession, cutoff: datetime, limit: int) -> int:
    """Up to `limit` call rows of every organisation made before `cutoff`, for the due
    loop's retention; rows another worker is deleting are skipped
    (`ix_mcp_call_created_at`)."""
    doomed = locked_batch(
        select(McpCall.id)
        .where(McpCall.created_at < cutoff)
        .limit(limit)
        .with_for_update(skip_locked=True),
        "doomed_mcp_calls",
    )
    stmt = delete(McpCall).where(McpCall.id == doomed.c.id)
    return int((await session.execute(stmt)).rowcount)  # type: ignore[attr-defined]
