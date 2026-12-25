"""What an agent's answer may take out through a token (design 2026-12-25, decision 7):
only what `/mcp` itself would read now, whatever the run read with the person's rights."""

import uuid

import pytest
from sqlalchemy import func, select

from app.modules.agents.run_models import EventKind, RunEvent
from app.modules.messaging.models import Message
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page, PageStatus
from tests.factories_commissioning import NOT_FOUND, Commissioning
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
        run = await commissioning.bench.run_of(run_id)
        of_run = select(func.max(RunEvent.seq)).where(RunEvent.run_id == run.id)
        session.add(
            RunEvent(
                org_id=run.org_id,
                run_id=run.id,
                attempt=1,
                seq=(await session.scalar(of_run) or 0) + 1,
                kind=EventKind.MARK,
                content={"read": read},
            )
        )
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


async def test_begun_afresh_the_history_cannot_be_judged(commissioning: Commissioning) -> None:
    run_id, _ = await _answered(commissioning)
    bench = commissioning.bench
    dm = f"/api/conversations/{bench.dm_id}"
    version = (await bench.people.alice.get(dm)).json()["version"]
    r = await bench.people.alice.post(f"{dm}/fresh-start", json={"version": version})
    assert r.status_code == 200, r.text
    text = (await commissioning.use("get_agent_run", run_id=run_id))[1]
    assert SECRET not in text and IN_THE_APP in text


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
