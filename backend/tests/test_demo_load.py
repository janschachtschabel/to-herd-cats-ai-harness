"""Loading the demo from the administration (plan Schlusspaket Task 3, decisions 1 to
8): one `demo_load` row per organisation, the owner's load through the public API in
the API process (`app/demo/runner.py`), the people locked on request."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.models import DemoLoad, DemoState
from app.demo.runner import DEVICE
from app.demo.service import EMAILS
from app.modules.audit.models import AuditLog
from app.modules.orgs.models import Organization
from app.modules.users.models import User
from tests.factories import login
from tests.factories_demo import PEOPLE_PASSWORD, DemoBench, demo_bench, worker

__all__ = ["demo_bench", "worker"]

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


async def _count(bench: DemoBench, table: str, where: str = "true") -> int:
    async with bench.db.database.session_factory() as session:
        return int(await session.scalar(text(f"SELECT count(*) FROM {table} WHERE {where}")) or 0)


async def _actions(bench: DemoBench) -> list[str]:
    async with bench.db.database.session_factory() as session:
        rows = await session.scalars(
            select(AuditLog.action).where(AuditLog.action.like("demo.%")).order_by(AuditLog.id)
        )
        return list(rows.all())


async def test_the_owner_loads_the_demo(demo_bench: DemoBench, worker: None) -> None:
    bench = demo_bench
    answer = await bench.load()
    assert answer.status_code == 202, answer.text
    assert answer.json()["state"] == "running"
    assert answer.json()["step"] == "people"  # no backup directory: no backup before

    load = await bench.wait()
    assert load["state"] == "done", load
    assert load["error_code"] is None
    assert load["agents"] == "skipped"  # no model assigned to everyone
    assert load["step"] == "agents"
    view = (await bench.owner.get("/api/admin/demo")).json()
    assert sorted(p["email"] for p in view["people"]) == sorted(EMAILS)
    assert all(p["active"] for p in view["people"])

    anna = await bench.make()
    await login(anna, "anna.nord@demo.example", PEOPLE_PASSWORD)
    spaces = (await anna.get("/api/spaces")).json()["items"]
    team = next(s for s in spaces if s["name"] == "Team Nord")
    space = team["id"]
    assert (await anna.get(f"/api/spaces/{space}/pages/tree")).json()["items"]
    assert len((await anna.get(f"/api/spaces/{space}/channels")).json()["items"]) == 2
    assert (await anna.get("/api/tickets", params={"space_id": space})).json()["items"]
    assert (await anna.get(f"/api/spaces/{space}/sprints")).json()["items"]
    assert (await anna.get(f"/api/spaces/{space}/calendars")).json()["items"]
    for key in ("ben.berg", "clara.klein"):
        await login(await bench.make(), f"{key}@demo.example", PEOPLE_PASSWORD)

    assert (await bench.owner.get("/api/ai/mcp")).json()["enabled"] is False
    for table in ("drive_account", "mailbox", "oidc_provider", "connector", "agent"):
        assert await _count(bench, table) == 0, table
    assert await _actions(bench) == ["demo.load_requested", "demo.loaded"]
    own = (await bench.owner.get("/api/auth/me/sessions")).json()["items"]
    assert [s for s in own if s["device"] == DEVICE] == []
    assert await _count(bench, "user_session", f"device = '{DEVICE}' AND expires_at > now()") == 0
