"""Questions a chat asked AI members (`run_ask`, `ask_repository.py`): `settle_due`, which
the run loop calls right before it ends the waiting runs whose time ran out
(`control.sweep_waiting`): a run that waits for an answer goes on when the asked run
ended, waits for a person itself, is gone, or the time is up. The call then runs again and
says which it was; no such run ever ends for having waited (`control_repository.
due_waiting` passes it over, also when more are due than one batch takes)."""

import uuid
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.models_base import utcnow
from app.modules.agents.ask_models import RunAsk
from app.modules.agents.ask_repository import unanswered
from app.modules.agents.control import resume_waiting
from app.modules.agents.run_models import Run, RunState

BATCH = 50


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
            unanswered(),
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


async def settle_due(session: AsyncSession, now: datetime | None = None) -> int:
    """Let the runs go on whose question is settled (the caller commits); how many."""
    due = await _due(session, now or utcnow())
    for org_id, run_id in due:
        await resume_waiting(session, org_id, run_id)
    return len(due)
