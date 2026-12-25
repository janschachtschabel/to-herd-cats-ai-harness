"""Commissioning AI members over `/mcp` (design 2026-12-25): the switch, who is offered
the tools, and `ask_agent`: her task in her direct messages with the agent, one run at a
time, nothing sent when none can begin."""

import uuid

from sqlalchemy import func, select

from app.modules.agents.models import AgentStatus
from app.modules.agents.run_models import Run, StopReason
from app.modules.audit.models import AuditLog
from app.modules.messaging.models import Message
from tests.factories_agents import make_agent
from tests.factories_commissioning import NOT_FOUND, Commissioning, switch
from tests.factories_tokens import new_token

TOOLS = {"list_agents", "ask_agent", "assign_ticket", "get_agent_run"}


async def _count(work: Commissioning, model: type[Run] | type[Message]) -> int:
    return int(await work.bench.session.scalar(select(func.count()).select_from(model)) or 0)


async def test_only_a_personal_write_token_is_offered_them(commissioning: Commissioning) -> None:
    alice = commissioning.bench.people.alice
    space = await commissioning.space("Nord")
    reader = await new_token(alice, name="Leser")
    scoped = await new_token(alice, name="Eng", mode="write", space_ids=[str(space.id)])
    assert await commissioning.offered() >= TOOLS
    assert not await commissioning.offered(reader) & TOOLS
    # Its run would act with all her rights, beyond the token's spaces.
    assert await commissioning.offered(scoped) & TOOLS == TOOLS - {"ask_agent"}
    ava = str(commissioning.bench.agent.id)
    await commissioning.unknown("ask_agent", scoped, agent_id=ava, task="Los")
    assert await _count(commissioning, Run) == 0


async def test_switched_off_they_are_gone_at_once(commissioning: Commissioning) -> None:
    run_id = await commissioning.ask("Fasse zusammen")
    await switch(commissioning.bench.people.admin, False)
    assert not await commissioning.offered() & TOOLS
    await commissioning.unknown("get_agent_run", run_id=run_id)


async def test_the_task_and_the_answer_stand_in_her_direct_messages(
    commissioning: Commissioning,
) -> None:
    bench = commissioning.bench
    bench.stub.state.replies.append({"content": "Drei Punkte."})
    run_id = await commissioning.ask("Fasse zusammen")
    assert "not begun" in (await commissioning.use("get_agent_run", run_id=run_id))[1]
    assert await bench.run_next() == StopReason.COMPLETED
    refused, text = await commissioning.use("get_agent_run", run_id=run_id)
    assert not refused and "done (completed)" in text and "Drei Punkte." in text
    said = {m["kind"]: m for m in await bench.messages()}
    assert said["human"]["body_md"] == "Fasse zusammen"
    assert said["human"]["via_token"] == "Claude Code"
    assert said["human"]["author"]["id"] == bench.people.id("alice")
    assert said["agent"]["body_md"] == "Drei Punkte."
    run = await bench.run_of(run_id)
    assert run.user_id == bench.people.users["alice"].id
    assert run.token_id == uuid.UUID(commissioning.token["id"])


async def test_one_task_at_a_time(commissioning: Commissioning) -> None:
    bench = commissioning.bench
    await commissioning.ask("Erstens")
    refused, text = await commissioning.use(
        "ask_agent", agent_id=str(bench.agent.id), task="Zweitens"
    )
    assert refused and "Nothing was sent" in text
    assert await _count(commissioning, Run) == 1
    assert [m["body_md"] for m in await bench.messages()] == ["Erstens"]
    await bench.run_next()
    await commissioning.ask("Zweitens")


async def test_an_agent_that_cannot_work_gets_nothing(commissioning: Commissioning) -> None:
    agent = commissioning.bench.agent
    agent.status = AgentStatus.PAUSED
    await commissioning.bench.session.flush()
    refused, text = await commissioning.use("ask_agent", agent_id=str(agent.id), task="Los")
    assert refused and "agent.paused" in text
    assert await _count(commissioning, Message) == 0
    assert str(agent.id) not in (await commissioning.use("list_agents"))[1]


async def test_someone_elses_agent_is_not_there(commissioning: Commissioning) -> None:
    bench = commissioning.bench
    theirs = await make_agent(bench.session, bench.people, bench.connection.id, name="Bobs Hilfe")
    theirs.owner_user_id = bench.people.users["bob"].id
    await bench.session.flush()
    _, listed = await commissioning.use("list_agents")
    assert str(bench.agent.id) in listed and "Bobs Hilfe" not in listed
    for unknown in (theirs.id, uuid.uuid4()):
        answer = await commissioning.use("ask_agent", agent_id=str(unknown), task="Los")
        assert answer == (True, answer[1]) and NOT_FOUND in answer[1]


async def test_the_task_is_in_no_audit_entry(commissioning: Commissioning) -> None:
    await commissioning.ask("Geheimes Vorhaben Zeder")
    entries = await commissioning.bench.session.scalars(select(AuditLog))
    assert "Zeder" not in "".join(str(entry.details) for entry in entries)
