"""Loading the demo from the administration (plan Schlusspaket Task 3, decisions 1 to
8): one `demo_load` row per organisation, the owner's load through the public API in
the API process (`app/demo/runner.py`), the people locked on request."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo.idle_agents import agents
from app.demo.models import DemoLoad, DemoState
from app.demo.runner import DEVICE
from app.demo.service import EMAILS
from app.modules.audit.models import AuditLog
from app.modules.orgs.models import Organization
from app.modules.skills.library import library as library_of
from app.modules.users.models import User
from tests.factories import CSRF, login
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
    # The build signs the people in to write as them; none of those sessions outlives
    # it (a person's profile would list a device she never used).
    demo_people = "user_id IN (SELECT id FROM app_user WHERE email LIKE '%@demo.example')"
    assert await _count(bench, "user_session", f"{demo_people} AND expires_at > now()") == 0
    view = (await bench.owner.get("/api/admin/demo")).json()
    assert sorted(p["email"] for p in view["people"]) == sorted(EMAILS)
    assert all(p["active"] for p in view["people"])

    anna = await bench.make()
    await login(anna, "anna.nord@demo.example", PEOPLE_PASSWORD)
    spaces = (await anna.get("/api/spaces")).json()["items"]
    team = next(s for s in spaces if s["name"] == "Team Nord")
    space = team["id"]
    assert (await anna.get(f"/api/spaces/{space}/pages/tree")).json()["items"]
    assert len((await anna.get(f"/api/spaces/{space}/channels")).json()["items"]) == 3
    assert (await anna.get("/api/tickets", params={"space_id": space})).json()["items"]
    assert (await anna.get(f"/api/spaces/{space}/sprints")).json()["items"]
    assert (await anna.get(f"/api/spaces/{space}/calendars")).json()["items"]
    for key in ("ben.berg", "clara.klein", "david.demir", "eva.engel", "farid.faris"):
        await login(await bench.make(), f"{key}@demo.example", PEOPLE_PASSWORD)

    assert (await bench.owner.get("/api/ai/mcp")).json()["enabled"] is False
    for table in ("drive_account", "mailbox", "oidc_provider", "connector", "agent"):
        assert await _count(bench, table) == 0, table
    assert await _actions(bench) == ["demo.load_requested", "demo.loaded"]
    own = (await bench.owner.get("/api/auth/me/sessions")).json()["items"]
    assert [s for s in own if s["device"] == DEVICE] == []
    assert await _count(bench, "user_session", f"device = '{DEVICE}' AND expires_at > now()") == 0


async def test_with_a_model_idle_agents_carry_library_skills(
    demo_bench: DemoBench, worker: None
) -> None:
    """Plan Task 6 Step 5, review RW2-4: with a model assigned to everyone the load
    adopts the agents' skills from the library organisation-wide, in the demo's
    language, and makes each agent in its team's space with the skills of its work;
    never a run, never a model call."""
    team = agents("de")
    names = {name for one in team for name in one.skills}
    library = {entry.name for entry in library_of().entries()}
    assert names <= library
    bench = demo_bench
    body: dict[str, object] = {"name": "Modell", "kind": "local", "models": ["m"]}
    body["base_url"] = "http://127.0.0.1:1/v1"
    made = await bench.owner.post("/api/ai/connections", json=body, headers=CSRF)
    assert made.status_code == 201, made.text
    target = {"connection_id": made.json()["id"], "model": "m"}
    assigned = await bench.owner.put(
        "/api/ai/assignments/default", json={"target": target, "version": 1}, headers=CSRF
    )
    assert assigned.status_code == 200, assigned.text
    first = team[0].skills[0]  # one the organisation holds already is taken as it is
    before = await bench.owner.post(
        "/api/skill-library/adopt", json={"names": [first]}, headers=CSRF
    )
    assert before.status_code == 200, before.text
    held_before = before.json()["adopted"][0]["skill_id"]

    assert (await bench.load()).status_code == 202
    load = await bench.wait()
    assert (load["state"], load["agents"]) == ("done", "made"), load

    skills = (await bench.owner.get("/api/skills")).json()["items"]
    adopted = {s["name"]: s["id"] for s in skills if s["name"] in names}
    assert set(adopted) == names
    assert adopted[first] == held_before
    other = team[1].skills[0]
    german = (await bench.owner.get(f"/api/skills/{adopted[other]}")).json()
    entry = library_of().get(other)
    assert entry is not None and german["description"] == entry.texts["de"].description
    made_agents = (await bench.owner.get("/api/agents")).json()["items"]
    assert sorted(a["name"] for a in made_agents) == sorted(one.name for one in team)
    carries = {one.name: {adopted[name] for name in one.skills} for one in team}
    for agent in made_agents:
        held = (await bench.owner.get(f"/api/agents/{agent['id']}/skills")).json()["skills"]
        assert {s["id"] for s in held} == carries[agent["name"]], agent["name"]
    assert await _count(bench, "run") == 0
    assert await _count(bench, "usage_record") == 0
