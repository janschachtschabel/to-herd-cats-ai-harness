"""Review G3-5: the archive before a load holds the load's own row (`running`, the same
id and `started_at`). Replaced with it while the task still runs, the task's last
write would pass the fence on the restored row and turn it `failed`; a restore since
the load began stops the task's writes instead, so the page reads `restored`."""

import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.models_base import utcnow
from app.demo.models import DemoLoad, DemoState
from app.demo.repository import RESTORED
from app.demo.runner import _Job, _Lost, _Progress
from app.modules.audit.models import AuditLog
from app.modules.users.models import User
from tests.real_db import RealDb


async def _restored_load(real_db: RealDb) -> _Job:
    now = utcnow()
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        load = DemoLoad(
            org_id=owner.org_id,
            state=DemoState.RUNNING,
            step="backup",
            requested_by=owner.id,
            started_at=now - timedelta(minutes=1),
        )
        session.add(load)
        await session.flush()
        session.add(
            AuditLog(
                org_id=owner.org_id,
                actor_type="system",
                actor_id=uuid.UUID(int=0),
                action=RESTORED,
                target_type="backup",
                target_id=uuid.uuid4(),
                created_at=now,
            )
        )
        return _Job(owner.org_id, load.id, load.started_at, owner.id, "x", None)


async def test_a_restore_since_the_load_began_stops_the_tasks_writes(real_db: RealDb) -> None:
    job = await _restored_load(real_db)
    progress = _Progress(real_db.database, job)
    await progress.failed("demo.step_failed")
    with pytest.raises(_Lost):
        await progress.step("people")
    async with real_db.database.session_factory() as session:
        load = await session.get(DemoLoad, job.load_id)
        assert load is not None
        assert (load.state, load.step) == (DemoState.RUNNING, "backup")
        failed = select(func.count()).where(AuditLog.action == "demo.load_failed")
        assert await session.scalar(failed) == 0
