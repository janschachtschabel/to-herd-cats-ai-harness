"""Third re-check of M10 task 18 (fix wave 3, RC2-18-1..4).

RC3-18-1: `search_past_runs` judges a tool result's hit by that one event's notes
(`event_reads(hit.content)`), but a tool call's event notes only what was *new to the
run* (`step_host`: `reads.own_spaces - own_spaces`, likewise pages). An earlier answer
that the take-up already carried (its spaces on the `mark` event) and that
`read_conversation` then returns leaves no `read.own_spaces` on the call's event: the
result's text holds the answer's words, its notes only the conversation's space. Once
the answer's space refuses the connection, the history window and `read_conversation`
leave the answer out, yet `search_past_runs` still hands its words to the model, out
of the earlier `read_conversation` result.

RC3-18-2 (same root, older): a page read twice in one run notes its page id on the
first call only, so the second result is found after the page was locked `no_ai`.
"""

import pytest
from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.toolbox import past_runs
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import SpaceKind
from app.modules.wiki.models import Page
from tests.factories_agents import Bench
from tests.factories_messaging import post
from tests.factories_spaces import MakeSpace
from tests.factories_tools import tool_context
from tests.factories_wiki import new_page, publish
from tests.factories_writing import Work
from tests.test_run_policy import SECRET, call, space_with_page


async def _ask(work: Work, channel: str, root_id: str, text: str) -> StopReason | None:
    bench = work.bench
    r = await bench.people.alice.post(
        f"/api/conversations/{channel}/messages",
        json={"body_md": text, "parent_id": root_id, "mentions": [str(bench.agent.id)]},
    )
    assert r.status_code == 201 and r.json()["agent_run"]["id"], r.text
    return await bench.run_next()


async def _tool_events(bench: Bench) -> list[RunEvent]:
    stmt = select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL).order_by(RunEvent.id)
    return list(await bench.session.scalars(stmt))


async def test_a_left_out_answer_does_not_come_back_through_search_past_runs(
    work: Work, make_space: MakeSpace
) -> None:
    bench = work.bench
    await bench.locate("local")
    r = await work.admin.post(f"/api/spaces/{work.space.id}/channels", json={"name": "werkbank"})
    assert r.status_code == 201, r.text
    channel = str(r.json()["id"])
    # Zebra: an open space, so a run in the channel reads it (`scope.py`)
    admin = bench.people.users["admin"]
    zebra = await make_space(SpaceKind.OPEN, members=[(admin, SpaceRole.EDITOR)])
    made = await new_page(work.admin, zebra.id, "Zebra", content_md=f"Kennwort {SECRET}.")
    page = await publish(work.admin, made)
    zebra.ai_policy, zebra.allowed_locations = AiPolicy.RESTRICTED, ["eu", "local"]
    await bench.session.flush()
    root = await post(bench.people.alice, channel, "Fragen an Ava")

    # run 1 reads the page of Zebra and answers with its words in the thread
    bench.stub.state.replies.extend(
        [call("read_page", page_id=page["id"]), {"content": f"Es ist {SECRET}."}]
    )
    assert await _ask(work, channel, root["id"], "@Ava was steht da?") == StopReason.COMPLETED
    # run 2 is given that answer (kept: Zebra allows `local`) and reads the thread again
    bench.stub.state.replies.extend(
        [call("read_conversation", replies_to=root["id"]), {"content": "Gern."}]
    )
    assert await _ask(work, channel, root["id"], "@Ava lies nach") == StopReason.COMPLETED
    page_read, read = await _tool_events(bench)
    assert page_read.content["spaces"] == [str(zebra.id)]  # run 1 read Zebra
    assert read.content["name"] == "read_conversation" and SECRET in read.content["text"]

    zebra.allowed_locations = ["eu"]  # Zebra no longer allows the connection
    await bench.session.flush()
    start = len(bench.stub.state.log)
    bench.stub.state.replies.extend(
        [call("search_past_runs", query="Es ist"), {"content": "Fertig."}]
    )  # the query names no word of Zebra: only a result can bring one
    outcome = await _ask(work, channel, root["id"], "@Ava such nach")
    searched = (await _tool_events(bench))[-1]
    assert searched.content["name"] == "search_past_runs"
    first = bench.stub.state.log[start].text
    assert SECRET not in first  # the window left both answers out (RC2-18-3)
    assert SECRET not in searched.content["text"]  # ... and the search must as well
    sent = "\n".join(r.text for r in bench.stub.state.log[start:])
    assert SECRET not in sent  # the words of Zebra reach no model call on `local`
    assert outcome == StopReason.COMPLETED


@pytest.mark.parametrize("times", [1, 2])
async def test_a_page_read_twice_is_not_found_once_it_is_locked(
    bench: Bench, make_space: MakeSpace, times: int
) -> None:
    """Read once (the control, passes): the locked page hides the result. Read twice:
    the second result notes no page and is found."""
    await bench.locate("local")
    _, page = await space_with_page(bench, make_space, AiPolicy.ANY)
    reading = [call("read_page", page_id=page["id"]) for _ in range(times)]
    bench.stub.state.replies.extend([*reading, {"content": "Gelesen."}])
    await bench.say("Lies")
    assert await bench.run_next() == StopReason.COMPLETED
    row = await bench.session.get(Page, page["id"])
    assert row is not None
    row.no_ai = True
    await bench.session.flush()
    ctx = await tool_context(bench)
    result = await past_runs.search_past_runs(ctx, past_runs.SearchPastRunsArgs(query=SECRET))
    assert SECRET not in result.text
