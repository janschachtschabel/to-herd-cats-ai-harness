"""What an agent may see is set per agent (Jan, 25 Dec 2026): with
`reads_open_spaces` off it reads only the spaces it is a member of, open ones too.
Judged through the run's rights, the search tool and the skills it may hold."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.modules.agents.repository import AgentRepository
from app.modules.spaces.models import SpaceKind
from tests.factories_agents import Bench
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish
from tests.test_run_scope_places import actor_in, dm_of, found, readable

WORD = "Okapi77"


async def set_open(bench: Bench, on: bool) -> None:
    path = f"/api/agents/{bench.agent.id}"
    now = (await bench.people.admin.get(path)).json()
    r = await bench.people.admin.patch(
        path, json={"version": now["version"], "reads_open_spaces": on}
    )
    assert r.status_code == 200, r.text
    assert r.json()["reads_open_spaces"] is on


async def test_an_agent_held_to_its_spaces_reads_no_other_open_space(
    bench: Bench, session: AsyncSession, make_space: MakeSpace
) -> None:
    alice = bench.people.users["alice"]
    other = await make_space(SpaceKind.OPEN, members=[(alice, SpaceRole.EDITOR)])
    chosen = await make_space(SpaceKind.OPEN, members=[(alice, SpaceRole.EDITOR)])
    await bench.join(chosen, SpaceRole.VIEWER)
    spaces = {"o": other, "s": chosen}
    admin = bench.people.admin
    for name, space in spaces.items():
        await publish(admin, await new_page(admin, space.id, f"Zebra {name}", content_md=WORD))
    dm = await dm_of(bench, "alice")

    actor = await actor_in(bench, dm.id)
    assert await readable(session, actor, spaces) == {"o", "s"}

    await set_open(bench, False)
    actor = await actor_in(bench, dm.id)
    assert await readable(session, actor, spaces) == {"s"}
    assert await found(bench, actor) == {"s"}

    await set_open(bench, True)
    actor = await actor_in(bench, dm.id)
    assert await readable(session, actor, spaces) == {"o", "s"}


async def test_the_switch_is_on_unless_said_otherwise(bench: Bench, session: AsyncSession) -> None:
    shown = (await bench.people.admin.get(f"/api/agents/{bench.agent.id}")).json()
    assert shown["reads_open_spaces"] is True
    r = await bench.people.admin.post(
        "/api/agents",
        json={
            "name": "Narrow",
            "connection_id": str(bench.connection.id),
            "model": "m1",
            "responsible_user_id": str(bench.people.users["admin"].id),
            "reads_open_spaces": False,
        },
    )
    assert r.status_code == 201, r.text
    roles = await AgentRepository(session, bench.agent.org_id).roles(r.json()["id"])
    assert roles == {}


async def test_an_owner_holds_her_personal_agent_to_her_own_space(bench: Bench) -> None:
    alice = bench.people.alice
    made = await alice.post("/api/agents", json={"name": "Mine", "personal": True})
    assert made.status_code == 201, made.text
    agent = made.json()
    r = await alice.patch(
        f"/api/agents/{agent['id']}", json={"version": agent["version"], "reads_open_spaces": False}
    )
    assert r.status_code == 200, r.text
    roles = await AgentRepository(bench.session, bench.agent.org_id).roles(agent["id"])
    assert len(roles) == 1  # her personal space
