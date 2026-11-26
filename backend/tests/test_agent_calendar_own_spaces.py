"""Plan M10 decision 20 after review R18-1: the spaces of the asking person's own rows
(read alone with the agent, outside the run's scope) are journaled as
`read.own_spaces` beside the spaces read by their rule; a replay restores them, the
policy check before every model call counts them (a policy tightened after the read
ends the run), and a later run that finds the run's words counts them too."""

import pytest
from sqlalchemy import select

from app.modules.agents import take_up
from app.modules.agents.journal import replay
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.ai.models import AiPolicy
from tests.factories_agent_calendar import WEEK as SPAN
from tests.factories_agent_calendar import own_event, team
from tests.factories_agents import Bench
from tests.factories_external import call
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.test_history_carries_policy import as_given
from tests.test_run_replay import Crash, die_after, take_up_again

WEEK = {"start": SPAN[0], "end": SPAN[1]}


async def _tool_events(bench: Bench) -> list[RunEvent]:
    rows = await bench.session.scalars(
        select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL).order_by(RunEvent.created_at)
    )
    return list(rows)


async def test_own_spaces_are_journaled_apart_and_replayed(bench: Bench) -> None:
    await own_event(bench, title="Zahnarzt")
    hers = await personal_space_of(bench.session, bench.people.users["alice"])
    bench.stub.state.replies.extend([call("list_events", **WEEK), {"content": "Erledigt."}])
    await bench.say("Was steht an?")
    assert await bench.run_next() == StopReason.COMPLETED
    (listed,) = await _tool_events(bench)
    assert listed.content["spaces"] == []  # not read by the space's rule
    assert listed.content["read"]["own_spaces"] == [str(hers.id)]
    events = await bench.session.scalars(select(RunEvent).order_by(RunEvent.seq))
    reads = replay(events).reads
    assert reads.own_spaces == {hers.id} and reads.spaces == set() and reads.personal


async def test_a_policy_tightened_after_the_read_ends_the_run(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The worker dies after `list_events` was journaled; her personal space is closed
    to AI meanwhile: the run taken up again stops before its next model call."""
    await own_event(bench, title="Zahnarzt")
    bench.stub.state.replies.extend([call("list_events", **WEEK), {"content": "Erledigt."}])
    await bench.say("Was steht an?")
    die_after(monkeypatch, "call_tool")
    with pytest.raises(Crash):
        await bench.run_next()
    monkeypatch.undo()
    hers = await personal_space_of(bench.session, bench.people.users["alice"])
    hers.ai_policy = AiPolicy.NONE
    await bench.session.flush()
    assert await take_up_again(bench) == StopReason.POLICY_BLOCKED


async def test_a_later_run_finding_the_words_counts_her_spaces(
    bench: Bench, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first run read her own event and answered with it; a later run alone with
    the agent finds that answer in `search_past_runs` and counts her
    personal space for the policy; with that space closed to AI since, no hit.
    (The agent belongs to a team: with no readable space at all the search finds no
    words.) The later runs' history holds the answer, which counts the space from
    their start (re-check RC18-1, `test_agent_calendar_recheck18.py`) or leaves it
    out once the space refuses the connection; here the history is given as it is, so
    the search's own check is what refuses (and counts the hits it left out)."""
    await team(bench, make_space, name="T")
    await own_event(bench, title="Zahnarzt")
    hers = await personal_space_of(bench.session, bench.people.users["alice"])
    bench.stub.state.replies.extend([call("list_events", **WEEK), {"content": "Montag: Zahnarzt."}])
    await bench.say("Was steht an?")
    assert await bench.run_next() == StopReason.COMPLETED
    monkeypatch.setattr(take_up, "judged_history", as_given)
    for _ in range(2):
        bench.stub.state.replies.extend(
            [call("search_past_runs", query="Zahnarzt"), {"content": "Gefunden."}]
        )
        await bench.say("Was war das noch?")
        assert await bench.run_next() == StopReason.COMPLETED
        hers.ai_policy = AiPolicy.NONE  # her personal space closed to AI since
        await bench.session.flush()
    _, found, refused = await _tool_events(bench)
    assert "Zahnarzt" in found.content["text"]  # marked already by its history window
    assert found.content["read"]["own_spaces"] == [str(hers.id)]
    assert "Zahnarzt" not in refused.content["text"]
    assert int(refused.content["attrs"]["left_out"]) >= 1
