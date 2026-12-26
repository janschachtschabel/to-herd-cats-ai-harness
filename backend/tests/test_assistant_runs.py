"""An answer in the AI chat: with the person's rights, on the person's language model."""

import uuid

from sqlalchemy import select

from app.core.permissions import SpaceRole
from app.modules.agents.executor_repository import claim
from app.modules.agents.run_models import RunState, StopReason
from app.modules.ai.models import AiPolicy, DataLocation, UsageRecord
from app.modules.spaces.models import Space
from tests.factories_agents import LEASE
from tests.factories_assistant import (
    Chatting,
    assign_default,
    call,
    chatting,
    make_connection,
    open_chat,
)
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["chatting"]

WORD = "Quastenflosser"


async def test_it_answers_on_the_asker_s_model_and_books_her_usage(chatting: Chatting) -> None:
    posted = await chatting.ask("Hallo", {"content": "Hallo Alice."})
    assert await chatting.run() == StopReason.COMPLETED
    assert "Hallo Alice." in await chatting.said()
    run = await chatting.bench.run_of(posted["agent_run"]["id"])
    assert run.connection_id == chatting.bench.connection.id
    used = (await chatting.bench.session.scalars(select(UsageRecord))).all()
    assert [u.user_id for u in used] == [chatting.bench.people.users["alice"].id]


async def _finds(chatting: Chatting, who: str) -> bool:
    chat = await open_chat(chatting.bench, who)
    chatting.bench.stub.state.log.clear()
    await chatting.ask(
        "Such", call("search", {"query": WORD}), {"content": "Fertig."}, who=who, chat=chat
    )
    assert await chatting.run() == StopReason.COMPLETED
    return "Laichplatz" in chatting.heard()


async def test_it_reads_what_the_person_reads_and_nothing_else(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    """A team space of hers without the chat being a member; not one of others, and an
    administrator's power opens none."""
    people = chatting.bench.people
    space = await make_space(name="Tiefsee", members=[(people.users["alice"], SpaceRole.EDITOR)])
    page = await new_page(people.alice, space.id, "Laichplatz", content_md=f"Der {WORD}.")
    await publish(people.alice, page)
    assert await _finds(chatting, "alice")
    assert not await _finds(chatting, "bob")
    assert not await _finds(chatting, "admin")
    space.ai_policy = AiPolicy.NONE
    await chatting.bench.session.flush()
    assert not await _finds(chatting, "alice")


async def test_without_an_assigned_model_it_says_so(chatting: Chatting) -> None:
    posted = await chatting.ask("Hallo")
    assert posted["agent_run"]["id"]
    await assign_default(chatting.bench.people.admin, None)
    stopped = await chatting.run()
    assert stopped == StopReason.RIGHTS_REVOKED


async def test_the_model_is_the_one_assigned_when_the_run_begins(chatting: Chatting) -> None:
    bench = chatting.bench
    posted = await chatting.ask("Hallo", {"content": "Da."})
    other = await make_connection(bench.people.admin, bench.stub, name="Zweite")
    await assign_default(bench.people.admin, other)
    assert await chatting.run() == StopReason.COMPLETED
    used = (await bench.session.scalars(select(UsageRecord))).one()
    assert str(used.connection_id) == other["id"]
    assert (await bench.run_of(posted["agent_run"]["id"])).state == RunState.DONE


async def test_the_connection_s_limit_of_runs_at_once_holds(chatting: Chatting) -> None:
    bench = chatting.bench
    bench.connection.max_concurrency = 1
    await bench.session.flush()
    await chatting.ask("Eins")
    second = await open_chat(bench, "bob")
    await chatting.ask("Zwei", who="bob", chat=second)
    assert await claim(bench.session, LEASE) is not None
    assert await claim(bench.session, LEASE) is None


async def test_an_area_switched_off_is_not_offered(chatting: Chatting) -> None:
    await chatting.set(areas={"tickets": "off", "mail": "read"})
    await chatting.ask("Hallo", {"content": "Da."})
    await chatting.run()
    offered = {t["function"]["name"] for t in chatting.bench.stub.state.log[-1].body["tools"]}
    assert not offered & {"read_ticket", "search_tickets", "create_ticket"}
    assert "search_mail" in offered and "draft_mail" not in offered
    assert {"search", "list_agents", "ask_agent", "read_conversation"} <= offered


async def test_search_leaves_out_the_kinds_it_may_not_read(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    alice = chatting.bench.people.alice
    space = await make_space(members=[(chatting.bench.people.users["alice"], SpaceRole.EDITOR)])
    r = await alice.post(f"/api/spaces/{space.id}/tickets", json={"title": f"{WORD} zu"})
    assert r.status_code == 201, r.text
    key = r.json()["key"]
    ask = call("search", {"query": WORD})
    await chatting.ask("Such", ask, {"content": "Ja."})
    await chatting.run()
    assert key in chatting.heard()
    chatting.bench.stub.state.log.clear()
    await chatting.set(areas={"tickets": "off"})
    other = await open_chat(chatting.bench)
    await chatting.ask("Such", ask, {"content": "Nein."}, chat=other)
    await chatting.run()
    assert key not in chatting.heard()


async def test_writing_waits_for_the_person_s_release(
    chatting: Chatting, make_space: MakeSpace
) -> None:
    alice = chatting.bench.people.alice
    space = await make_space(members=[(chatting.bench.people.users["alice"], SpaceRole.EDITOR)])
    make = call("create_ticket", {"space_id": str(space.id), "title": "Drucker"})
    await chatting.ask("Leg an", make, {"content": "Angelegt."})
    assert await chatting.run() is None
    assert (await alice.get("/api/tickets")).json()["items"] == []
    [asked] = (await alice.get("/api/approvals")).json()["items"]
    r = await alice.post(
        f"/api/approvals/{asked['id']}/decide", json={"decision": "approve", "version": 1}
    )
    assert r.status_code == 200, r.text
    assert await chatting.run() == StopReason.COMPLETED
    assert [t["title"] for t in (await alice.get("/api/tickets")).json()["items"]] == ["Drucker"]


async def test_a_model_without_tools_is_told_that_it_can_look_nothing_up(
    chatting: Chatting,
) -> None:
    bench = chatting.bench
    alice = bench.people.alice
    assert (await alice.get("/api/assistant")).json()["without_tools"] is False
    await chatting.ask("Hallo", {"content": "Da."})
    await chatting.run()
    assert "with your tools" in chatting.heard()
    bench.connection.supports_tools = False
    await bench.session.flush()
    assert (await alice.get("/api/assistant")).json()["without_tools"] is True
    bench.stub.state.log.clear()
    chat = await open_chat(bench)
    await chatting.ask("Hallo", {"content": "Da."}, chat=chat)
    assert await chatting.run() == StopReason.COMPLETED
    assert "You have no tools here" in chatting.heard()
    assert "read_attachment" not in chatting.heard()


async def test_a_file_put_into_a_chat_is_judged_by_the_asker_s_own_model(
    chatting: Chatting,
) -> None:
    """Her space open to models on one's own computers alone: the stub's is none."""
    bench = chatting.bench
    alice, own = bench.people.alice, bench.people.users["alice"].id
    spaces = (await alice.get("/api/spaces?limit=100")).json()["items"]
    [space_id] = [s["id"] for s in spaces if s["owner_user_id"] == str(own)]
    url = f"/api/spaces/{space_id}/files/page"
    assert (await alice.post(url)).json()["no_ai"] is False
    space = await bench.session.get_one(Space, uuid.UUID(space_id))
    space.ai_policy, space.allowed_locations = AiPolicy.RESTRICTED, ["local"]
    await bench.session.flush()
    assert (await alice.post(url)).json()["no_ai"] is True
    bench.connection.data_location = DataLocation.LOCAL
    await bench.session.flush()
    assert (await alice.post(url)).json()["no_ai"] is False
