"""Re-check RC18-1: what a run read keeps its policy and data location in later runs.
An agent's message carries the run that wrote it (`Message.run_id`), and that run's
journal says what it read (`spaces`, `own_spaces`). When a later run takes such a
message into its context (its history window, `read_conversation`), those spaces join
its `own_spaces`: they count for the strictest policy and data location, never for
sight or the leak rule. The history's share is journaled on the `mark` event
(`read.own_spaces`, without `read.personal` it marks nothing), so a replay restores
it; others never see the spaces in the run view."""

import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents import take_up
from app.modules.agents.journal import replay
from app.modules.agents.run_models import EventKind, Run, RunEvent, StopReason
from app.modules.agents.run_repository import RunRepository
from app.modules.agents.toolbox.external import POLICY_REFUSED
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import Space
from app.runtime.context import Turn
from tests.factories_external import Ext, call
from tests.factories_spaces import MakeSpace
from tests.test_run_policy import SECRET, space_with_page


async def as_given(
    session: AsyncSession, org_id: uuid.UUID, turns: Sequence[Turn], *_: object
) -> take_up.History:
    """A history given as it is (patched over `take_up.judged_history`): no answer
    left out, nothing carried."""
    return take_up.History(list(turns))


async def _read_in_run_one(ext: Ext, make_space: MakeSpace) -> tuple[Space, str]:
    """Run 1 reads a page of a space that allows only `eu` and `local` (the model's
    connection is `local`) and answers with its words; the `external` server's read
    tool is granted."""
    bench = ext.bench
    await bench.locate("local")
    await ext.grant(search_issues="allow")
    space, page = await space_with_page(bench, make_space, AiPolicy.RESTRICTED, ["eu", "local"])
    bench.stub.state.replies.extend(
        [call("read_page", page_id=page["id"]), {"content": f"Das Kennwort ist {SECRET}."}]
    )
    await bench.say("Was steht auf der Seite?")
    assert await bench.run_next() == StopReason.COMPLETED
    return space, await ext.name("search_issues")


async def _latest_run(ext: Ext) -> Run:
    run = (await ext.bench.session.scalars(select(Run).order_by(Run.created_at.desc()))).first()
    assert run is not None
    return run


async def _events_of(ext: Ext, run: Run) -> list[RunEvent]:
    stmt = select(RunEvent).where(RunEvent.run_id == run.id).order_by(RunEvent.seq)
    return list(await ext.bench.session.scalars(stmt))


async def test_a_page_read_in_one_run_does_not_reach_an_external_call_in_the_next(
    ext: Ext, make_space: MakeSpace
) -> None:
    space, name = await _read_in_run_one(ext, make_space)
    bench = ext.bench
    first = await _latest_run(ext)
    bench.stub.state.replies.extend([call(name, q=SECRET), {"content": "Erledigt."}])
    await bench.say("Such danach im Tracker")
    assert await bench.run_next() == StopReason.COMPLETED
    assert ext.stub.state.calls == []  # the answer's words never reach the server
    assert (await ext.tool_events())[-1]["text"] == POLICY_REFUSED
    run = await _latest_run(ext)
    events = await _events_of(ext, run)
    (mark,) = [e for e in events if e.kind == EventKind.MARK]
    assert mark.content == {
        "read": {"own_spaces": [str(space.id)]},
        "source": "conversation",
        "runs": [str(first.id)],  # whose answer it was given
    }
    reads = replay(events).reads  # restored after a lost worker
    assert reads.own_spaces == {space.id} and space.id not in reads.spaces
    assert not reads.personal
    assert not await RunRepository(bench.session, run.org_id).marked(run.id)  # no mark
    # Where the policy allows the server's location, the call goes out.
    await ext.patch_server(data_location="eu")
    bench.stub.state.replies.extend([call(name, q="about it"), {"content": "Erledigt."}])
    await bench.say("Und jetzt?")
    assert await bench.run_next() == StopReason.COMPLETED
    assert ext.stub.state.calls == [("search_issues", {"q": "about it"})]


async def test_others_see_the_history_mark_without_its_spaces(
    ext: Ext, make_space: MakeSpace
) -> None:
    space, name = await _read_in_run_one(ext, make_space)
    bench = ext.bench
    bench.stub.state.replies.append({"content": "Gern."})
    await bench.say("Danke")
    assert await bench.run_next() == StopReason.COMPLETED
    run = await _latest_run(ext)

    async def marks(client: Any) -> list[dict[str, Any]]:
        r = await client.get(f"/api/runs/{run.id}/events", params={"limit": 100})
        assert r.status_code == 200, r.text
        return [e for e in r.json()["items"] if e["kind"] == "mark"]

    (theirs,) = await marks(bench.people.admin)
    assert theirs["content"] == {"source": "conversation", "read": {"personal": False}}
    assert str(space.id) not in str(theirs)
    (mine,) = await marks(bench.people.alice)
    assert mine["content"]["read"] == {"own_spaces": [str(space.id)]}


async def test_read_conversation_carries_the_spaces_of_the_answers_it_returns(
    ext: Ext, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the history given as it is (nothing carried by the window):
    `read_conversation` returns run 1's answer, and the space its run read joins the
    run's `own_spaces` with the result."""
    space, name = await _read_in_run_one(ext, make_space)
    monkeypatch.setattr(take_up, "judged_history", as_given)
    bench = ext.bench
    bench.stub.state.replies.extend(
        [call("read_conversation"), call(name, q=SECRET), {"content": "Erledigt."}]
    )
    await bench.say("Lies nach und such danach")
    assert await bench.run_next() == StopReason.COMPLETED
    assert ext.stub.state.calls == []
    events = await _events_of(ext, await _latest_run(ext))
    assert not [e for e in events if e.kind == EventKind.MARK]
    (read,) = [e for e in events if e.content.get("name") == "read_conversation"]
    assert SECRET in read.content["text"]
    assert read.content["read"]["own_spaces"] == [str(space.id)]
    assert str(space.id) not in read.content["spaces"]  # the policy only
    assert replay(events).reads.own_spaces == {space.id}
