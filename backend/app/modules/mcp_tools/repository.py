"""The SQL of `mcp_call` (plan M8 decision 6) and of the runs a token began."""

import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import and_, case, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import locked_batch
from app.modules.agents.run_models import EventKind, Run, RunEvent
from app.modules.mcp_tools.models import McpCall
from app.modules.messaging.models import Conversation, Message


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

    async def known(self, run_ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """Those of the runs that still exist (they go with their agent)."""
        stmt = select(Run.id).where(Run.org_id == self.org_id, Run.id.in_(run_ids))
        return set(await self.session.scalars(stmt))

    async def calls(self, run_ids: Collection[uuid.UUID]) -> list[tuple[uuid.UUID, str, str]]:
        """The tool calls of the runs: run, tool and, of the list of spaces, the result."""
        name = RunEvent.content["name"].astext
        listed = and_(name == "list_tree", RunEvent.content["args"]["space_id"].astext.is_(None))
        text = case((listed, RunEvent.content["text"].astext), else_="")
        stmt = select(RunEvent.run_id, func.coalesce(name, ""), func.coalesce(text, "")).where(
            RunEvent.org_id == self.org_id,
            RunEvent.run_id.in_(run_ids),
            RunEvent.kind == EventKind.TOOL_CALL,
        )
        return [(row[0], row[1], row[2]) for row in await self.session.execute(stmt)]

    async def behind(self, run_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, set[uuid.UUID]]:
        """The runs whose answers each run was given, as its take-ups noted them
        (`agents/take_up.py`, `runs`); a run without a note is not in the result."""
        runs = RunEvent.content["runs"]
        stmt = select(RunEvent.run_id, runs).where(
            RunEvent.org_id == self.org_id,
            RunEvent.run_id.in_(run_ids),
            RunEvent.kind == EventKind.MARK,
            runs.is_not(None),
        )
        found: dict[uuid.UUID, set[uuid.UUID]] = {}
        for run_id, noted in await self.session.execute(stmt):
            found.setdefault(run_id, set()).update(uuid.UUID(one) for one in noted or [])
        return found

    async def earlier(self, run_ids: Collection[uuid.UUID], limit: int) -> set[uuid.UUID]:
        """Every run that wrote something into the conversation of one of `run_ids`
        before that one ended, deleted messages included, back to the conversation's
        fresh start (unless that came later than the run); at most `limit`."""
        fresh = Conversation.fresh_start_at
        stmt = (
            select(Message.run_id)
            .distinct()
            .join(Conversation, Conversation.id == Message.conversation_id)
            .join(Run, Run.conversation_id == Conversation.id)
            .where(
                Message.org_id == self.org_id,
                Run.org_id == self.org_id,
                Run.id.in_(run_ids),
                Message.run_id.is_not(None),
                Message.created_at <= func.coalesce(Run.finished_at, func.now()),
                or_(fresh.is_(None), fresh > Run.started_at, Message.created_at > fresh),
            )
            .limit(limit)
        )
        return {run_id for run_id in await self.session.scalars(stmt) if run_id is not None}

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
