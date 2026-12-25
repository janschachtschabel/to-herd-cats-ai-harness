"""What an agent's answer may take out through a token (design 2026-12-25, decision 7):
only what `/mcp` itself would read now, whatever the run read with the person's rights."""

import uuid
from typing import Any

import pytest
from mcp.shared.exceptions import MCPError
from sqlalchemy import func, select

from app.core.permissions import SpaceRole
from app.modules.agents.run_models import EventKind, RunEvent, RunState, StopReason
from app.modules.mcp_tools.run_answer import KEPT_IN
from app.modules.messaging.models import Message
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page, PageStatus
from tests.factories_agents import assign_default
from tests.factories_commissioning import NOT_FOUND, Commissioning
from tests.factories_external import call
from tests.factories_mcp_endpoint import text_of
from tests.factories_tokens import new_token

SECRET = "Der Preis ist 4711."
IN_THE_APP = "stands in the app alone"


async def _answered(work: Commissioning) -> tuple[str, Page]:
    space = await work.space("Nord")
    page = await work.page(space, "Preisliste")
    run_id = await work.ask("Was kostet es?")
    await work.read_and_answer(page["id"], SECRET)
    row = await work.bench.session.get(Page, uuid.UUID(page["id"]))
    assert row is not None
    return run_id, row


async def _event(
    work: Commissioning, run_id: str, kind: EventKind, content: dict[str, object]
) -> None:
    session = work.bench.session
    run = await work.bench.run_of(run_id)
    last = await session.scalar(select(func.max(RunEvent.seq)).where(RunEvent.run_id == run.id))
    seq = (last or 0) + 1
    session.add(
        RunEvent(org_id=run.org_id, run_id=run.id, attempt=1, seq=seq, kind=kind, content=content)
    )
    await session.flush()


async def test_what_the_token_reads_too_goes_out(commissioning: Commissioning) -> None:
    run_id, _ = await _answered(commissioning)
    assert SECRET in (await commissioning.use("get_agent_run", run_id=run_id))[1]


@pytest.mark.parametrize("since", ["draft", "locked", "policy", "personal", "drive", "deleted"])
async def test_what_it_would_not_read_stays_in_the_app(
    commissioning: Commissioning, since: str
) -> None:
    run_id, page = await _answered(commissioning)
    session = commissioning.bench.session
    read: dict[str, object] = {}
    if since == "draft":
        page.status = PageStatus.DRAFT
    elif since == "locked":
        page.no_ai = True
    elif since == "policy":
        found = await session.get(Space, page.space_id)
        assert found is not None
        await commissioning.close_to_clients(found)
    elif since == "personal":
        read = {"personal": True}
    elif since == "drive":
        read = {"drive_files": ["abc"]}
    else:
        answer = next(m for m in await commissioning.bench.messages() if m["kind"] == "agent")
        row = await session.get(Message, uuid.UUID(answer["id"]))
        assert row is not None
        row.deleted_at = row.created_at
    if read:
        await _event(commissioning, run_id, EventKind.MARK, {"read": read})
    await session.flush()
    refused, text = await commissioning.use("get_agent_run", run_id=run_id)
    assert not refused and "done (completed)" in text and IN_THE_APP in text
    assert SECRET not in text


async def test_an_earlier_answer_in_the_history_counts_too(commissioning: Commissioning) -> None:
    _, page = await _answered(commissioning)
    commissioning.bench.stub.state.replies.append({"content": f"Wie gesagt: {SECRET}"})
    later = await commissioning.ask("Noch einmal?")
    await commissioning.bench.run_next()
    assert SECRET in (await commissioning.use("get_agent_run", run_id=later))[1]
    page.status = PageStatus.DRAFT
    await commissioning.bench.session.flush()
    text = (await commissioning.use("get_agent_run", run_id=later))[1]
    assert SECRET not in text and IN_THE_APP in text


async def _say_again(work: Commissioning, *calls: dict[str, Any]) -> str:
    """Another run in the same direct messages, which repeats what stands there."""
    work.bench.stub.state.replies.extend([*calls, {"content": f"Wie gesagt: {SECRET}"}])
    run_id = await work.ask("Noch einmal?")
    await work.bench.run_next()
    return run_id


async def _delete_answers(work: Commissioning) -> None:
    session = work.bench.session
    for row in await session.scalars(select(Message).where(Message.run_id.is_not(None))):
        row.deleted_at = row.created_at
    await session.flush()


async def _kept_in(work: Commissioning, run_id: str) -> None:
    refused, text = await work.use("get_agent_run", run_id=run_id)
    assert not refused and SECRET not in text and IN_THE_APP in text


async def test_a_deleted_earlier_answer_still_counts(commissioning: Commissioning) -> None:
    """Also at one remove: the last run saw only the second answer, not the first."""
    _, page = await _answered(commissioning)
    await _say_again(commissioning)
    first = await commissioning.bench.session.scalar(
        select(Message).where(Message.run_id.is_not(None)).order_by(Message.id).limit(1)
    )
    assert first is not None
    first.deleted_at = first.created_at
    await commissioning.bench.session.flush()
    last = await _say_again(commissioning)
    assert SECRET in (await commissioning.use("get_agent_run", run_id=last))[1]
    page.no_ai = True
    await commissioning.bench.session.flush()
    await _kept_in(commissioning, last)


async def test_what_it_looked_up_in_the_conversation_counts(commissioning: Commissioning) -> None:
    """`read_conversation` reaches beyond the window the run was given."""
    _, page = await _answered(commissioning)
    await _delete_answers(commissioning)
    last = await _say_again(commissioning, call("read_conversation"))
    assert SECRET in (await commissioning.use("get_agent_run", run_id=last))[1]
    page.no_ai = True
    await commissioning.bench.session.flush()
    await _kept_in(commissioning, last)


async def test_begun_afresh_a_new_answer_rests_on_nothing_before(
    commissioning: Commissioning,
) -> None:
    """The way out once something kept in stands in the conversation."""
    old, page = await _answered(commissioning)
    page.no_ai = True
    await commissioning.bench.session.flush()
    bench = commissioning.bench
    dm = f"/api/conversations/{bench.dm_id}"
    version = (await bench.people.alice.get(dm)).json()["version"]
    r = await bench.people.alice.post(f"{dm}/fresh-start", json={"version": version})
    assert r.status_code == 200, r.text
    await _kept_in(commissioning, old)
    bench.stub.state.replies.append({"content": "Guten Tag."})
    run_id = await commissioning.ask("Hallo?")
    await bench.run_next()
    assert "Guten Tag." in (await commissioning.use("get_agent_run", run_id=run_id))[1]


@pytest.mark.parametrize("tool", [*sorted(KEPT_IN), "ext_wetter_abfragen"])
async def test_a_tool_whose_reads_nobody_notes_keeps_the_answer_in(
    commissioning: Commissioning, tool: str
) -> None:
    run_id, _ = await _answered(commissioning)
    await _event(commissioning, run_id, EventKind.TOOL_CALL, {"name": tool, "text": "x"})
    await _kept_in(commissioning, run_id)
    later = await _say_again(commissioning)  # and every answer that rests on it
    await _kept_in(commissioning, later)


async def test_the_names_of_spaces_it_listed_count(commissioning: Commissioning) -> None:
    hidden = await commissioning.space("Geheimprojekt")
    replies = [call("list_tree"), {"content": SECRET}]
    commissioning.bench.stub.state.replies.extend(replies)
    run_id = await commissioning.ask("Welche Bereiche gibt es?")
    await commissioning.bench.run_next()
    assert SECRET in (await commissioning.use("get_agent_run", run_id=run_id))[1]
    await commissioning.close_to_clients(hidden)
    await _kept_in(commissioning, run_id)


async def test_the_titles_of_pages_it_listed_count(commissioning: Commissioning) -> None:
    space = await commissioning.space("Nord")
    page = await commissioning.page(space, "Preisliste")
    replies = [call("list_tree", space_id=str(space.id)), {"content": SECRET}]
    commissioning.bench.stub.state.replies.extend(replies)
    run_id = await commissioning.ask("Welche Seiten gibt es?")
    await commissioning.bench.run_next()
    assert SECRET in (await commissioning.use("get_agent_run", run_id=run_id))[1]
    row = await commissioning.bench.session.get(Page, uuid.UUID(page["id"]))
    assert row is not None
    row.no_ai = True
    await commissioning.bench.session.flush()
    await _kept_in(commissioning, run_id)


async def test_the_statuses_a_refusal_names_count(commissioning: Commissioning) -> None:
    space = await commissioning.space("Nord", role=SpaceRole.EDITOR)
    alice = commissioning.bench.people.alice
    r = await alice.post(f"/api/spaces/{space.id}/tickets", json={"kind": "task", "title": "T"})
    assert r.status_code == 201, r.text
    replies = [call("set_ticket_status", key=r.json()["key"], status="?"), {"content": SECRET}]
    commissioning.bench.stub.state.replies.extend(replies)
    run_id = await commissioning.ask("Welche Status gibt es?")
    await commissioning.bench.run_next()
    assert SECRET in (await commissioning.use("get_agent_run", run_id=run_id))[1]
    await commissioning.close_to_clients(space)
    await _kept_in(commissioning, run_id)


async def test_without_ai_there_is_no_run_any_more(commissioning: Commissioning) -> None:
    run_id, _ = await _answered(commissioning)
    await assign_default(commissioning.bench.people.admin, None)
    # the offer goes with the right, or the run is unknown: nothing tells of it
    async with commissioning.connect(commissioning.token["secret"]) as client:
        try:
            result = await client.call_tool("get_agent_run", {"run_id": run_id})
        except MCPError as error:
            assert "Unknown tool" in str(error)
            return
    assert result.is_error and NOT_FOUND in text_of(result)


async def test_a_run_that_did_not_finish_says_only_that(commissioning: Commissioning) -> None:
    run_id = await commissioning.ask("Was kostet es?")
    run = await commissioning.bench.run_of(run_id)
    run.state, run.stop_reason = RunState.DONE, StopReason.CANCELLED
    run.finished_at = run.created_at
    await commissioning.bench.session.flush()
    _, text = await commissioning.use("get_agent_run", run_id=run_id)
    assert "did not finish" in text and IN_THE_APP not in text


async def test_only_the_very_token_that_began_it(commissioning: Commissioning) -> None:
    run_id, _ = await _answered(commissioning)
    bench = commissioning.bench
    other = await new_token(bench.people.alice, name="Anderes", mode="write")
    bobs = await new_token(bench.people.bob, name="Bob", mode="write")
    unknown = await commissioning.use("get_agent_run", run_id=str(uuid.uuid4()))
    assert unknown[0] and NOT_FOUND in unknown[1]
    for token in (other, bobs):
        refused, text = await commissioning.use("get_agent_run", token, run_id=run_id)
        assert refused and NOT_FOUND in text
    # A run her own message in the app began is no token's.
    said = await bench.say("Und hier?")
    refused, text = await commissioning.use("get_agent_run", run_id=said["agent_run"]["id"])
    assert refused and NOT_FOUND in text
