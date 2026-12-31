"""What the agent that keeps a wiki may write itself (`wiki_care/guard.py`): its own pages,
the index and the log. Pages of people, the sources and its rules it changes by a proposal
alone, whatever a source talks it into; that does not rest on its instructions."""

import hashlib
import uuid
from typing import Any

import pytest
from sqlalchemy import func, select

from app.core.clock import utcnow
from app.modules.agents.approvals.models import Approval
from app.modules.agents.run_models import Run
from app.modules.agents.toolbox.wiki_tools import A_PERSONS_PAGE
from app.modules.proposals.models import PageProposal
from app.modules.wiki.models import Page
from app.modules.wiki_care.guard import only_by_proposal
from tests.factories_agents import Bench
from tests.factories_wiki import new_page, publish
from tests.factories_writing import events
from tests.test_automation_events import take_in
from tests.test_run_policy import call
from tests.test_vault_zip import pack
from tests.test_wiki_care import own_space, pages_of, set_up
from tests.test_wiki_care_at_work import results, woken


@pytest.fixture
async def space(bench: Bench) -> dict[str, Any]:
    found = await own_space(bench.people.alice)
    await set_up(bench.people.alice, found["id"])
    return found


async def saves(bench: Bench, page_id: object, content: str) -> list[dict[str, Any]]:
    """The two calls (preview, save) of `update_page` by the run waiting now."""
    run = await bench.session.scalar(select(Run).where(Run.state == "queued"))
    page = await bench.session.get(Page, uuid.UUID(str(page_id)), populate_existing=True)
    assert run is not None and page is not None
    parts = (
        str(run.id),
        str(page.id),
        str(page.version),
        hashlib.sha256(page.content_md.encode()).hexdigest(),
        hashlib.sha256(content.encode()).hexdigest(),
    )
    token = hashlib.sha256("|".join(parts).encode()).hexdigest()[:32]
    args = {"page_id": str(page_id), "content_md": content, "reason": "Quelle"}
    return [call("update_page", **args), call("update_page", **args, token=token)]


async def run_with(bench: Bench, *calls: dict[str, Any]) -> list[str]:
    """What the carer's run makes of the calls: the results of its tools."""
    before = len(await results(bench))
    bench.stub.state.replies.extend([*calls, {"content": "Fertig."}])
    assert await bench.run_next() == "completed"
    return (await results(bench))[before:]


async def wake(bench: Bench, sid: object) -> None:
    alice = bench.people.alice
    title = f"Anlass {len(await pages_of(bench, sid))}"
    await publish(alice, await new_page(alice, sid, title, content_md="x"))
    await take_in(bench, "page.changed", utcnow())
    await woken(bench)


async def test_pages_of_people_the_sources_and_the_rules_change_by_proposal_only(
    bench: Bench, space: Any
) -> None:
    alice, sid = bench.people.alice, space["id"]
    hers = await publish(alice, await new_page(alice, sid, "Preisliste", content_md="5 Euro.\n"))
    pages = await pages_of(bench, sid)
    below = await publish(
        alice, await new_page(alice, sid, "Mai", parent_id=pages["Quellen"].id, content_md="A.\n")
    )
    r = await alice.post(
        f"/api/spaces/{sid}/import",
        content=pack({"Artikel.md": "# Artikel\n\nBienen."}),
        headers={"content-type": "application/zip"},
    )
    assert r.is_success, r.text
    before = await pages_of(bench, sid)
    kept = [before[t].id for t in ("Artikel", "Quellen", "Regeln der Wiki-Pflege")]
    kept += [uuid.UUID(hers["id"]), uuid.UUID(below["id"])]
    await wake(bench, sid)
    calls = [c for page_id in kept for c in await saves(bench, page_id, "50 Euro.\n")]
    said = await run_with(bench, *calls)
    assert len(said) == 10
    assert all(A_PERSONS_PAGE in line for line in said)
    after = {p.id: p.content_md for p in (await pages_of(bench, sid)).values()}
    texts = {p.id: p.content_md for p in before.values()}
    assert {i: after[i] for i in kept} == {i: texts[i] for i in kept}
    assert await bench.session.scalar(select(func.count()).select_from(Approval)) == 0


async def test_it_may_propose_there(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    hers = await publish(alice, await new_page(alice, sid, "Preisliste", content_md="5 Euro.\n"))
    await wake(bench, sid)
    args = {"page_id": hers["id"], "content_md": "50 Euro.\n", "reason": "Quelle"}
    await run_with(bench, call("propose_page_change", **args))
    assert await bench.session.scalar(select(func.count()).select_from(PageProposal)) == 1


async def test_index_log_and_its_own_pages_it_writes_itself(bench: Bench, space: Any) -> None:
    sid = space["id"]
    await wake(bench, sid)
    await run_with(bench, call("create_page", space_id=sid, title="Bienen", content_md="x"))
    for title in ("Verzeichnis", "Protokoll der Wiki-Pflege", "Bienen"):
        page = (await pages_of(bench, sid))[title]
        await wake(bench, sid)
        await run_with(bench, *await saves(bench, page.id, "- neu"))
        assert (await pages_of(bench, sid))[title].content_md == "- neu"


async def test_what_a_person_corrected_on_its_page_stands(bench: Bench, space: Any) -> None:
    """Also when she took a change of it back."""
    alice, sid = bench.people.alice, space["id"]
    await wake(bench, sid)
    await run_with(bench, call("create_page", space_id=sid, title="Bienen", content_md="falsch"))
    made = (await pages_of(bench, sid))["Bienen"]
    body = {"content_md": "richtig", "version": made.version}
    assert (await alice.patch(f"/api/pages/{made.id}", json=body)).is_success
    await wake(bench, sid)
    said = await run_with(bench, *await saves(bench, made.id, "falsch"))
    assert all(A_PERSONS_PAGE in line for line in said)
    assert (await pages_of(bench, sid))["Bienen"].content_md == "richtig"


async def test_a_page_called_index_elsewhere_is_no_index(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    hers = await publish(alice, await new_page(alice, sid, "Buch", content_md="x"))
    below = await publish(
        alice, await new_page(alice, sid, "Verzeichnis", parent_id=hers["id"], content_md="A")
    )
    await wake(bench, sid)
    said = await run_with(bench, *await saves(bench, below["id"], "B"))
    assert all(A_PERSONS_PAGE in line for line in said)


async def test_other_agents_write_as_before(bench: Bench, space: Any) -> None:
    """The limit is the carer's: once another took over, the one before has none."""
    sid = space["id"]
    rules = (await pages_of(bench, sid))["Regeln der Wiki-Pflege"]
    care = (await bench.people.alice.get(f"/api/spaces/{sid}/care")).json()["carer"]
    assert await only_by_proposal(bench.session, uuid.UUID(care["agent_id"]), rules)
    assert not await only_by_proposal(bench.session, bench.agent.id, rules)
    assert len(await events(bench.session, "page.changed")) > 0
