"""Loading the demo from the administration (plan Schlusspaket Task 3, decisions 1 to
8): one `demo_load` row per organisation, the owner's load through the public API in
the API process (`app/demo/runner.py`), the people locked on request."""

from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.models import DemoLoad, DemoState
from app.modules.orgs.models import Organization
from app.modules.users.models import User

AT = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


async def test_the_table_holds_one_load_per_organisation(
    session: AsyncSession, org: Organization, owner_user: User
) -> None:
    session.add(
        DemoLoad(
            org_id=org.id,
            state=DemoState.DONE,
            step="calendar",
            requested_by=owner_user.id,
            started_at=AT,
        )
    )
    await session.flush()
    session.add(
        DemoLoad(
            org_id=org.id,
            state=DemoState.RUNNING,
            step="people",
            requested_by=owner_user.id,
            started_at=AT,
        )
    )
    with pytest.raises(IntegrityError):
        await session.flush()
