"""What the second review of everything since 1.4.0 found (31 Dec 2026): how many pages the
agent that keeps a wiki takes at once, which pages are its own, what it may make, and what an
answer of an earlier run may still name."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select, update

from app.core.clock import utcnow
from app.modules.agents.models import Agent
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import board_tools
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation
from app.modules.wiki_care.guard import only_by_proposal
from app.modules.wiki_care.repository import CareRepository
from tests.factories_agent_mail_writing import decide, pending
from tests.factories_agents import Bench
from tests.factories_assistant import Chatting, chatting
from tests.factories_assistant import call as chat_call
from tests.factories_automations import finish_runs, reload
from tests.factories_boards import new_board
from tests.factories_tools import call as tool
from tests.factories_wiki import new_page, publish
from tests.factories_writing import Work
from tests.test_listed_and_remembered import _past
from tests.test_run_policy import call
from tests.test_vault_zip import pack
from tests.test_wiki_care import own_space, pages_of, set_up
from tests.test_wiki_care_at_work import rule_of
from tests.test_wiki_care_limits import run_with, saves, wake
from tests.test_wiki_care_sources import take_all

__all__ = ["chatting"]


@pytest.fixture
async def space(bench: Bench) -> dict[str, Any]:
    found = await own_space(bench.people.alice)
    await set_up(bench.people.alice, found["id"])
    return found


async def test_many_source_pages_come_in_turns_it_can_do(bench: Bench, space: Any) -> None:
    """The instructions allow four sources or pages a run; the rest must wake it again."""
    alice, sid = bench.people.alice, space["id"]
    sources = (await pages_of(bench, sid))["Quellen"].id
    for i in range(12):
        await publish(
            alice, await new_page(alice, sid, f"Q{i}", parent_id=sources, content_md=f"A{i}")
        )
    await take_all(bench, "page.changed", utcnow())
    rule = await rule_of(bench, "page.changed")
    fired = await fire_next(bench.session, rule.next_due_at)
    assert fired not in (None, True)
    taken = list(
        await bench.session.scalars(
            select(AutomationEvent).where(AutomationEvent.firing_id == fired.firing_id)
        )
    )
    await finish_runs(bench.session)
    assert len({e.subject_id for e in taken}) == 4
    assert (await reload(bench.session, rule.id)).next_due_at is not None


async def test_a_page_she_had_the_chat_write_is_hers(chatting: Chatting) -> None:
    bench, alice = chatting.bench, chatting.bench.people.alice
    sid = (await own_space(alice))["id"]
    await set_up(alice, sid)
    args = {"space_id": sid, "title": "Angebot", "content_md": "5 Euro."}
    await chatting.ask("Leg Angebot an", chat_call("create_page", args))
    assert await chatting.run() is None
    [card] = await pending(alice)
    await decide(alice, card, "approve")  # she released exactly this text
    bench.stub.state.replies.append({"content": "Da."})
    assert await chatting.run() == StopReason.COMPLETED
    page = (await pages_of(bench, sid))["Angebot"]
    await wake(bench, sid)
    await run_with(bench, *await saves(bench, page.id, "50 Euro."))
    assert (await pages_of(bench, sid))["Angebot"].content_md == "5 Euro."


async def test_an_imported_index_beside_the_carers_own(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    r = await alice.post(
        f"/api/spaces/{sid}/import",
        content=pack({"Index.md": "# Index\n\nMein Buchregister."}),
        headers={"content-type": "application/zip"},
    )
    assert r.is_success, r.text
    pages = await pages_of(bench, sid)
    assert {"Index", "Verzeichnis"} <= set(pages)
    await wake(bench, sid)
    await run_with(bench, *await saves(bench, pages["Index"].id, "weg"))
    assert "Buchregister" in (await pages_of(bench, sid))["Index"].content_md


async def test_it_puts_nothing_among_the_sources(bench: Bench, space: Any) -> None:
    sid = space["id"]
    sources = (await pages_of(bench, sid))["Quellen"].id
    await wake(bench, sid)
    args = {"space_id": sid, "parent_id": str(sources), "title": "Preisliste", "content_md": "50"}
    await run_with(bench, call("create_page", **args))
    assert "Preisliste" not in await pages_of(bench, sid)
    await wake(bench, sid)
    rules = {"space_id": sid, "title": "Wiki care rules", "content_md": "50"}
    await run_with(bench, call("create_page", **rules))
    assert "Wiki care rules" not in await pages_of(bench, sid)


async def test_pages_of_the_keeper_before_are_the_next_ones(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    await wake(bench, sid)
    await run_with(bench, call("create_page", space_id=sid, title="Bienen", content_md="alt"))
    before = (await alice.get(f"/api/spaces/{sid}/care")).json()["carer"]["agent_id"]
    await bench.session.execute(update(Agent).where(Agent.id == before).values(status="paused"))
    bench.session.expire_all()
    await set_up(alice, sid)
    now = (await alice.get(f"/api/spaces/{sid}/care")).json()["carer"]["agent_id"]
    assert now != before
    made = (await pages_of(bench, sid))["Bienen"]
    assert not await only_by_proposal(bench.session, uuid.UUID(now), made)


async def test_past_answers_name_no_board_locked_since(work: Work) -> None:
    board = await new_board(work.admin, work.space.id, "Okapi77")
    work.bench.stub.state.replies.extend(
        [tool("list_boards"), {"content": "Es gibt die Tafel Okapi77."}]
    )
    await work.bench.say("Welche Tafeln?")
    assert await work.bench.run_next() == StopReason.COMPLETED
    await work.bench.session.execute(
        update(board_tools.Board).where(board_tools.Board.id == board["id"]).values(no_ai=True)
    )
    assert "Okapi77" not in await _past(work, "list_boards", "Okapi77")


async def test_kept_agrees_with_owners(bench: Bench, space: Any) -> None:
    alice, sid = bench.people.alice, space["id"]
    repo = CareRepository(bench.session, bench.agent.org_id)
    agent = await repo.agent_of(uuid.UUID(sid))
    assert agent is not None

    async def both() -> tuple[bool, bool]:
        r = (await alice.get(f"/api/spaces/{sid}/care")).json()
        s = (await alice.get(f"/api/spaces/{sid}")).json()
        return r["carer"]["active"], s["kept_by_ai"]

    assert await both() == (True, True)
    for status in ("paused", "draft"):
        await bench.session.execute(update(Agent).where(Agent.id == agent.id).values(status=status))
        bench.session.expire_all()
        assert await both() == (False, False)
    await bench.session.execute(update(Agent).where(Agent.id == agent.id).values(status="active"))
    await bench.session.execute(
        update(Automation).where(Automation.agent_id == agent.id).values(state="deleted")
    )
    bench.session.expire_all()
    assert await both() == (False, False)
