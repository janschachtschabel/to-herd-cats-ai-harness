"""An agent that keeps a space's wiki (`modules/wiki_care`): what setting it up makes, who
may, and that the parts then work together."""

from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.clock import utcnow
from app.core.config import get_settings
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation
from app.modules.wiki.models import Page
from app.modules.wiki_care import texts
from tests.factories_agents import Bench
from tests.factories_wiki import new_page, publish
from tests.test_automation_events import take_in
from tests.test_run_policy import call


async def own_space(client: AsyncClient) -> dict[str, Any]:
    items = (await client.get("/api/spaces")).json()["items"]
    return dict(next(s for s in items if s["kind"] == "personal"))


async def set_up(client: AsyncClient, space_id: object, mode: str = "write") -> dict[str, Any]:
    r = await client.post(f"/api/spaces/{space_id}/care", json={"mode": mode})
    assert r.status_code == 201, r.text
    return dict(r.json())


async def pages_of(bench: Bench, space_id: object) -> dict[str, Page]:
    rows = await bench.session.scalars(
        select(Page).where(Page.space_id == space_id).execution_options(populate_existing=True)
    )
    return {page.title: page for page in rows}


async def test_a_person_lets_an_agent_of_her_own_keep_her_space(bench: Bench) -> None:
    alice = bench.people.alice
    space = await own_space(alice)
    path = f"/api/spaces/{space['id']}/care"
    nothing = {"carer": None, "obstacle": None, "personal": True, "sources": None, "rules": None}
    assert (await alice.get(path)).json() == nothing
    made = await new_page(alice, space["id"], "Quellen", content_md="Meine")
    await publish(alice, made)

    care = await set_up(alice, space["id"])
    carer = care["carer"]
    assert (carer["mode"], carer["active"], carer["manageable"]) == ("write", True, True)
    agent = (await alice.get(f"/api/agents/{carer['agent_id']}")).json()
    assert (agent["level"], agent["autonomous"], agent["reads_open_spaces"]) == (3, True, False)
    assert agent["owner_user_id"] == str(bench.people.id("alice"))
    pages = await pages_of(bench, space["id"])
    assert set(pages) >= {"Regeln der Wiki-Pflege", "Verzeichnis", "Protokoll der Wiki-Pflege"}
    assert pages["Quellen"].content_md == "Meine"  # taken as it is
    assert all(str(pages[t].id) in agent["instructions"] for t in texts.of("de").titles.values())
    assert (await own_space(alice))["agent_write_policy"] == "direct"
    tasks = (await alice.get("/api/automations", params={"limit": 50})).json()["items"]
    assert {(t["kind"], t["event_type"]) for t in tasks} == {
        ("event", "page.changed"),
        ("event", "attachment.uploaded"),
        ("recurring", None),
    }
    assert {t["watch_space"]["id"] for t in tasks if t["watch_space"]} == {space["id"]}
    here = (await alice.get(f"/api/spaces/{space['id']}/automations")).json()["items"]
    assert {t["event_type"] for t in here} == {"page.changed", "attachment.uploaded"}

    again = await alice.post(path, json={"mode": "write"})
    assert (again.status_code, again.json()["error"]["code"]) == (409, "wiki_care.taken")


async def test_proposing_changes_no_rule_of_the_space(bench: Bench) -> None:
    alice = bench.people.alice
    space = await own_space(alice)
    care = await set_up(alice, space["id"], "propose")
    agent = (await alice.get(f"/api/agents/{care['carer']['agent_id']}")).json()
    assert (agent["level"], agent["autonomous"], care["carer"]["mode"]) == (2, False, "propose")
    assert (await own_space(alice))["agent_write_policy"] == "propose"


async def test_only_who_manages_agents_and_the_space_sets_it_up_for_a_team(bench: Bench) -> None:
    admin, alice = bench.people.admin, bench.people.alice
    space = (await admin.post("/api/spaces", json={"name": "Vertrieb", "kind": "open"})).json()
    path = f"/api/spaces/{space['id']}/care"
    assert (await alice.get(path)).json()["obstacle"] == "not_allowed"
    refused = await alice.post(path, json={"mode": "write"})
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "wiki_care.not_allowed")
    assert await pages_of(bench, space["id"]) == {}

    care = await set_up(admin, space["id"])
    assert care["carer"]["name"] == "Wiki-Pflege Vertrieb"
    members = (await admin.get(f"/api/spaces/{space['id']}/members")).json()["items"]
    assert (care["carer"]["agent_id"], "editor") in {(m["member_id"], m["role"]) for m in members}
    seen = (await alice.get(path)).json()  # whoever reads the space sees who keeps it
    assert (seen["carer"]["name"], seen["carer"]["manageable"]) == ("Wiki-Pflege Vertrieb", False)


async def test_the_pages_are_named_as_they_are_called(bench: Bench) -> None:
    alice = bench.people.alice
    space = await own_space(alice)
    made = await new_page(alice, space["id"], "Sources", content_md="Mine")
    await publish(alice, made)
    care = await set_up(alice, space["id"])
    assert care["sources"] == {"id": made["id"], "title": "Sources"}
    assert care["rules"]["title"] == "Regeln der Wiki-Pflege"


async def test_an_admin_joins_a_space_before_an_agent_keeps_it(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "Zu", "kind": "team"})).json()
    path = f"/api/spaces/{space['id']}"
    me, alice = (
        {"member_type": "user", "member_id": str(bench.people.id(name)), "role": "admin"}
        for name in ("admin", "alice")
    )
    assert (await admin.put(f"{path}/members", json=alice)).is_success
    assert (await admin.delete(f"{path}/members/user/{me['member_id']}")).is_success
    assert (await admin.get(f"{path}/care")).json()["obstacle"] == "not_member"
    refused = await admin.post(f"{path}/care", json={"mode": "write"})
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "wiki_care.not_member")
    assert (await admin.put(f"{path}/members", json=me)).is_success
    await set_up(admin, space["id"])


async def kept(client: AsyncClient, space_id: str) -> tuple[bool, bool]:
    """What the space itself and the list of spaces say."""
    one = (await client.get(f"/api/spaces/{space_id}")).json()
    items = (await client.get("/api/spaces")).json()["items"]
    return one["kept_by_ai"], next(s for s in items if s["id"] == space_id)["kept_by_ai"]


async def test_every_reader_learns_that_ai_keeps_the_wiki_while_it_does(bench: Bench) -> None:
    admin, alice = bench.people.admin, bench.people.alice
    space = (await admin.post("/api/spaces", json={"name": "Offen", "kind": "open"})).json()
    assert space["kept_by_ai"] is False
    carer = (await set_up(admin, space["id"]))["carer"]
    off = f"/api/ai/assignments/users/{bench.people.id('alice')}"
    assert (await admin.put(off, json={"no_ai": True, "version": None})).is_success
    assert await kept(alice, space["id"]) == (True, True)
    told = (await alice.get(f"/api/spaces/{space['id']}")).text
    assert carer["agent_id"] not in told and carer["name"] not in told

    path = f"/api/agents/{carer['agent_id']}"
    version = (await admin.get(path)).json()["version"]
    assert (await admin.patch(path, json={"status": "paused", "version": version})).is_success
    assert await kept(alice, space["id"]) == (False, False)


async def test_an_agent_that_rests_is_replaced(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "Team", "kind": "team"})).json()
    first = (await set_up(admin, space["id"]))["carer"]
    path = f"/api/agents/{first['agent_id']}"
    version = (await admin.get(path)).json()["version"]
    assert (await admin.patch(path, json={"status": "paused", "version": version})).is_success
    second = (await set_up(admin, space["id"]))["carer"]
    assert second["agent_id"] != first["agent_id"]
    assert len(await pages_of(bench, space["id"])) == 4  # the same pages
    tasks = (await admin.get("/api/automations", params={"limit": 50})).json()["items"]
    assert [t["agent"]["id"] for t in tasks] == [second["agent_id"]] * 3


async def test_what_ai_may_not_read_is_kept_by_none(bench: Bench) -> None:
    admin = bench.people.admin
    body = {"name": "Zu", "kind": "team", "ai_policy": "none"}
    space = (await admin.post("/api/spaces", json=body)).json()
    path = f"/api/spaces/{space['id']}/care"
    assert (await admin.get(path)).json()["obstacle"] == "space_closed"
    r = await admin.post(path, json={"mode": "write"})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "wiki_care.space_closed")


async def test_without_ai_nobody_learns_of_an_agent(bench: Bench) -> None:
    admin, alice = bench.people.admin, bench.people.alice
    space = (await admin.post("/api/spaces", json={"name": "Offen", "kind": "open"})).json()
    await set_up(admin, space["id"])
    path = f"/api/ai/assignments/users/{bench.people.id('alice')}"
    assert (await admin.put(path, json={"no_ai": True, "version": None})).is_success
    refused = await alice.get(f"/api/spaces/{space['id']}/care")
    assert (refused.status_code, refused.json()["error"]["code"]) == (404, "ai.not_found")


async def test_a_limit_leaves_nothing_behind(bench: Bench, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ai_automations_max", 2)
    alice = bench.people.alice
    space = await own_space(alice)
    r = await alice.post(f"/api/spaces/{space['id']}/care", json={"mode": "write"})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "automation.limit")


async def test_a_changed_page_is_taken_in_by_the_agent_itself(bench: Bench) -> None:
    """The parts together: a page changes, the agent wakes after the quiet time and writes a
    page without asking anybody; its own page does not wake it again."""
    alice = bench.people.alice
    space = await own_space(alice)
    await set_up(alice, space["id"])
    source = await new_page(alice, space["id"], "Artikel", content_md="Bienen tanzen.")
    await publish(alice, source)
    now = utcnow()
    await take_in(bench, "page.changed", now)
    rule = await bench.session.scalar(
        select(Automation).where(Automation.event_type == "page.changed")
    )
    assert rule is not None and rule.next_due_at is not None
    assert await fire_next(bench.session, rule.next_due_at + timedelta(seconds=1)) is not None
    bench.stub.state.replies.extend(
        [
            call("read_page", page_id=source["id"]),
            call(
                "create_page",
                space_id=space["id"],
                title="Bienen",
                content_md="Bienen verständigen sich im Tanz.",
            ),
            {"content": "Eine Seite über Bienen angelegt."},
        ]
    )
    assert await bench.run_next() == "completed"
    page = (await pages_of(bench, space["id"]))["Bienen"]
    assert page.status == "published"
    after = rule.next_due_at
    await take_in(bench, "page.changed", now + timedelta(hours=1))  # its own page's
    await bench.session.refresh(rule)
    assert rule.next_due_at == after
