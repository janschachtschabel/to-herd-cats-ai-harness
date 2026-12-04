"""Review of plan M10 task 18, finding R18-2: an own event in a space the agent
belongs to and the asking person does not is noted as a space read (`Reads.spaces`),
and the run's next check ends it (`rights_revoked`: the person does not read it)."""

from sqlalchemy import select

from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from tests.factories_agent_calendar import event_in, invite_to, team
from tests.factories_agents import Bench
from tests.factories_external import call
from tests.factories_spaces import MakeSpace

WEEK = {"start": "2026-11-22T00:00:00Z", "end": "2026-11-29T00:00:00Z"}


async def test_an_own_event_in_a_space_only_the_agent_reads_does_not_end_the_run(
    bench: Bench, make_space: MakeSpace
) -> None:
    """Bob invites Alice to an event of a team the agent is a member of and she is not:
    alone with the agent she reads it (it is hers), and the run goes on."""
    theirs = await team(bench, make_space, members=("bob",), name="Bobs Team")
    invited = await event_in(bench, theirs.calendar, "bob", title="Abstimmung")
    await invite_to(bench, invited, "bob", "alice")
    bench.stub.state.replies.extend([call("list_events", **WEEK), {"content": "Abstimmung."}])
    await bench.say("Was steht an?")
    result = await bench.run_next()
    (listed,) = await bench.session.scalars(
        select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL)
    )
    assert "Abstimmung" in listed.content["text"] and listed.content["read"]["personal"] is True
    assert result == StopReason.COMPLETED
