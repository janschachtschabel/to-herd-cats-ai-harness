"""`assign_ticket` over `/mcp` (design 2026-12-25, decision 5): the app's rules, the
run it begins named in the answer, also for a token limited to the ticket's space."""

import re

from app.core.permissions import SpaceRole
from app.modules.agents.models import AgentStatus
from tests.factories_commissioning import NOT_FOUND, RUN, Commissioning
from tests.factories_tickets import new_ticket
from tests.factories_tokens import new_token


async def test_a_ticket_goes_to_an_agent_and_its_run_begins(commissioning: Commissioning) -> None:
    bench = commissioning.bench
    space = await commissioning.space("Nord", role=SpaceRole.EDITOR)
    ticket = await new_ticket(bench.people.alice, space.id, "Angebot prüfen")
    scoped = await new_token(
        bench.people.alice, name="Eng", mode="write", space_ids=[str(space.id)]
    )
    to_ava = {"assignee_type": "agent", "assignee_id": str(bench.agent.id), "reason": "Bitte"}
    refused, text = await commissioning.use(
        "assign_ticket", scoped, key=f"HC-{ticket['number']}", **to_ava
    )
    found = RUN.search(text)
    assert not refused and found is not None, text
    bench.stub.state.replies.append({"content": "Geprüft."})
    await bench.run_next()
    _, text = await commissioning.use("get_agent_run", scoped, run_id=found[1])
    assert "Geprüft." in text
    # Another token of hers did not begin it.
    assert NOT_FOUND in (await commissioning.use("get_agent_run", run_id=found[1]))[1]


async def test_it_says_when_no_run_began(commissioning: Commissioning) -> None:
    bench = commissioning.bench
    space = await commissioning.space("Nord", role=SpaceRole.EDITOR)
    ticket = await new_ticket(bench.people.alice, space.id, "Angebot prüfen")
    bench.agent.status = AgentStatus.PAUSED
    await bench.session.flush()
    key = f"HC-{ticket['number']}"
    refused, text = await commissioning.use(
        "assign_ticket",
        key=key,
        assignee_type="agent",
        assignee_id=str(bench.agent.id),
        reason="Bitte",
    )
    assert not refused and re.search("No run began", text)
    refused, text = await commissioning.use(
        "assign_ticket",
        key=key,
        assignee_type="user",
        assignee_id=bench.people.id("alice"),
        reason="Ich selbst",
    )
    assert not refused and text.count("run") == 0


async def test_a_ticket_out_of_sight_is_an_unknown_one(commissioning: Commissioning) -> None:
    space = await commissioning.space("Nord", role=SpaceRole.EDITOR)
    other = await commissioning.space("Süd", role=SpaceRole.EDITOR)
    ticket = await new_ticket(commissioning.bench.people.alice, other.id, "Fern")
    scoped = await new_token(
        commissioning.bench.people.alice, name="Eng", mode="write", space_ids=[str(space.id)]
    )
    refused, text = await commissioning.use(
        "assign_ticket",
        scoped,
        key=f"HC-{ticket['number']}",
        assignee_type="agent",
        assignee_id=str(commissioning.bench.agent.id),
        reason="Bitte",
    )
    assert refused and NOT_FOUND in text
