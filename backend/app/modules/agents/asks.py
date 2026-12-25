"""Questions a chat asked AI members (`run_ask`, `ask_repository.py`): `settle_due`, which
the run loop calls right before it ends the waiting runs whose time ran out
(`control.sweep_waiting`): a run that waits for an answer goes on when the asked run
ended, waits for a person itself, is gone, or the time is up. The call then runs again and
says which it was; no such run ever ends for having waited."""

import uuid
from datetime import datetime

from sqlalchemy import Integer, cast, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.models_base import utcnow
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.control import resume_waiting
from app.modules.agents.run_models import EventKind, Run, RunEvent, RunState

BATCH = 50


async def _due(session: AsyncSession, now: datetime) -> list[tuple[uuid.UUID, uuid.UUID]]:
    """(organisation, run) of the waiting runs whose question is settled, across
    organisations (the worker's); rows somebody else holds are passed over. A call that
    has its result already (it timed out) waits for nothing: the run waits for another."""
    asked = aliased(Run)
    answered = (
        select(RunEvent.id)
        .where(
            RunEvent.run_id == RunAsk.run_id,
            RunEvent.kind == EventKind.TOOL_CALL,
            cast(RunEvent.content["step"].astext, Integer) == RunAsk.step,
            RunEvent.content["call_id"].astext == RunAsk.call_id,
        )
        .correlate(RunAsk)
        .exists()
    )
    stmt = (
        select(Run.org_id, Run.id)
        .join(RunAsk, RunAsk.run_id == Run.id)
        .outerjoin(asked, asked.id == RunAsk.asked_run_id)
        .where(
            Run.state == RunState.WAITING,
            ~answered,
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
