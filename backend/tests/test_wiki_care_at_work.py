"""What the review of `modules/wiki_care` found: the agent at its work, and who keeps a
space when things change."""

from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import select

from app.core.clock import utcnow
from app.core.principal import SystemRole
from app.modules.agents.run_models import EventKind, RunEvent
from app.modules.audit.models import AuditLog
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation, AutomationState
from app.modules.wiki_care import texts
from tests.factories import login
from tests.factories_agents import Bench
from tests.factories_wiki import new_page, publish
from tests.test_automation_events import take_in
from tests.test_run_policy import call
from tests.test_wiki_attachments import _uploaded
from tests.test_wiki_care import own_space, pages_of, set_up


async def rule_of(bench: Bench, event: str | None) -> Automation:
    stmt = select(Automation).where(
        Automation.event_type == event if event else Automation.event_type.is_(None),
        Automation.state != AutomationState.DELETED,
    )
    rule = await bench.session.scalar(stmt.execution_options(populate_existing=True))
    assert rule is not None
    return rule


async def results(bench: Bench) -> list[str]:
    rows = await bench.session.scalars(
        select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL).order_by(RunEvent.id)
    )
    return [str(r.content) for r in rows]


async def woken(bench: Bench, event: str = "page.changed") -> Any:
    rule = await rule_of(bench, event)
    assert rule.next_due_at is not None
    fired = await fire_next(bench.session, rule.next_due_at + timedelta(seconds=1))
    assert fired not in (None, True)
    return rule


@pytest.fixture
async def alice_space(bench: Bench) -> dict[str, Any]:
    return await own_space(bench.people.alice)


# --- rights and leaks ----------------------------------------------------------------


async def test_a_draft_in_the_space_stops_no_write(bench: Bench, alice_space: Any) -> None:
    """An agent that works on its own does not see it, so it may write what others read."""
    alice, sid = bench.people.alice, alice_space["id"]
    await set_up(alice, sid)
    await new_page(alice, sid, "Angefangen")  # an ordinary draft of hers
    await publish(alice, await new_page(alice, sid, "Artikel", content_md="Bienen."))
    await take_in(bench, "page.changed", utcnow())
    await woken(bench)
    bench.stub.state.replies.extend(
        [
            call("list_tree", space_id=sid),
            call("create_page", space_id=sid, title="Bienen", content_md="x", reason="r"),
            {"content": "Fertig."},
        ]
    )
    assert await bench.run_next() == "completed"
    assert "Angefangen" not in " ".join(await results(bench))
    assert "Bienen" in await pages_of(bench, sid), (await results(bench))[-1]


async def test_who_else_learns_of_a_personal_carer(bench: Bench, alice_space: Any) -> None:
    await set_up(bench.people.alice, alice_space["id"])
    for who in ("bob", "gast"):
        client = getattr(bench.people, who)
        r = await client.get(f"/api/spaces/{alice_space['id']}/care")
        assert (r.status_code, r.json()["error"]["code"]) == (404, "space.not_found")
        r = await client.post(f"/api/spaces/{alice_space['id']}/care", json={"mode": "write"})
        assert r.status_code == 404
    r = await bench.people.admin.post(
        f"/api/spaces/{alice_space['id']}/care", json={"mode": "write"}
    )
    assert r.status_code == 403


async def test_an_admins_look_at_a_personal_carer_is_audited(
    bench: Bench, alice_space: Any
) -> None:
    await set_up(bench.people.alice, alice_space["id"])
    r = await bench.people.admin.get(f"/api/spaces/{alice_space['id']}/care")
    assert r.status_code == 200 and r.json()["carer"]
    said = set(await bench.session.scalars(select(AuditLog.action)))
    assert "agent.admin_access" in said


async def test_a_file_in_a_team_space_is_read_and_a_page_written(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "T", "kind": "team"})).json()
    await set_up(admin, space["id"])
    sources = (await pages_of(bench, space["id"]))["Quellen"]
    file = await _uploaded(admin, {"id": str(sources.id)}, "a.txt", b"Bienen tanzen.")
    await take_in(bench, "attachment.uploaded", utcnow())
    await woken(bench, "attachment.uploaded")
    bench.stub.state.replies.extend(
        [
            call("read_attachment", attachment_id=file["id"]),
            call("list_tree", space_id=space["id"]),
            call("create_page", space_id=space["id"], title="Bienen", content_md="x", reason="r"),
            {"content": "Fertig."},
        ]
    )
    assert await bench.run_next() == "completed"
    assert "Bienen" in await pages_of(bench, space["id"]), await results(bench)


async def test_the_weekly_check_writes_in_a_team_space(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "T", "kind": "team"})).json()
    await set_up(admin, space["id"])
    rule = await rule_of(bench, None)
    assert rule.next_due_at is not None
    await fire_next(bench.session, rule.next_due_at + timedelta(seconds=1))
    bench.stub.state.replies.extend(
        [
            call("list_tree", space_id=space["id"]),
            call("create_page", space_id=space["id"], title="Neu", content_md="x", reason="r"),
            {"content": "Geprüft."},
        ]
    )
    assert await bench.run_next() == "completed"
    assert "Neu" in await pages_of(bench, space["id"]), await results(bench)


# --- what the documents and the dialog say --------------------------------------------


async def test_files_are_collected_for_a_quarter_of_an_hour(bench: Bench, alice_space: Any) -> None:
    alice = bench.people.alice
    await set_up(alice, alice_space["id"])
    sources = (await pages_of(bench, alice_space["id"]))["Quellen"]
    await _uploaded(alice, {"id": str(sources.id)}, "a.txt", b"Bienen tanzen.")
    now = utcnow()
    await take_in(bench, "attachment.uploaded", now)
    rule = await rule_of(bench, "attachment.uploaded")
    # the file is not even converted yet
    assert rule.next_due_at == now + timedelta(minutes=15)


async def test_what_the_file_task_writes_wakes_nothing(bench: Bench, alice_space: Any) -> None:
    alice, sid = bench.people.alice, alice_space["id"]
    await set_up(alice, sid)
    sources = (await pages_of(bench, sid))["Quellen"]
    await _uploaded(alice, {"id": str(sources.id)}, "a.txt", b"Bienen tanzen.")
    await take_in(bench, "attachment.uploaded", utcnow())
    await woken(bench, "attachment.uploaded")
    bench.stub.state.replies.extend(
        [
            call("create_page", space_id=sid, title="Bienen", content_md="x", reason="r"),
            {"content": "Fertig."},
        ]
    )
    assert await bench.run_next() == "completed"
    await take_in(bench, "page.changed", utcnow())  # the agent's own page
    assert (await rule_of(bench, "page.changed")).next_due_at is None


async def test_a_long_log_is_read_whole(bench: Bench, alice_space: Any) -> None:
    """In parts: `update_page` replaces the whole text by what was read."""
    alice, sid = bench.people.alice, alice_space["id"]
    log = "\n".join(
        f"- 2026-12-30: [[Seite {i}]] aus [Datei {i}](/api/attachments/"
        f"0193f0a0-0000-7000-8000-{i:012d}) aufgenommen."
        for i in range(100)
    )
    await publish(alice, await new_page(alice, sid, "Protokoll der Wiki-Pflege", content_md=log))
    await set_up(alice, sid)
    page = (await pages_of(bench, sid))["Protokoll der Wiki-Pflege"]
    await take_in(bench, "page.changed", utcnow())
    await woken(bench)
    bench.stub.state.replies.extend(
        [
            call("read_page", page_id=str(page.id)),
            call("read_page", page_id=str(page.id), part=2),
            {"content": "Ok."},
        ]
    )
    assert await bench.run_next() == "completed"
    seen = bench.stub.state.texts()
    assert "Seite 0]]" in seen
    assert "Seite 99]]" in seen


# --- partial state ---------------------------------------------------------------------


async def second_admin(make_user: Any, make_client: Any) -> Any:
    user = await make_user(SystemRole.ADMIN, name="Zoe")
    client = await make_client(csrf=True)
    await login(client, user.email)
    return user, client


async def replaced_by_another(bench: Bench, make_user: Any, make_client: Any) -> Any:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "O", "kind": "open"})).json()
    first = (await set_up(admin, space["id"]))["carer"]
    path = f"/api/agents/{first['agent_id']}"
    version = (await admin.get(path)).json()["version"]
    assert (await admin.patch(path, json={"status": "paused", "version": version})).is_success
    _, other = await second_admin(make_user, make_client)
    await set_up(other, space["id"])
    return admin, path


async def test_at_most_one_active_agent_keeps_a_space(
    bench: Bench, make_user: Any, make_client: Any
) -> None:
    """Replaced by another manager and resumed later, the first one works on."""
    admin, path = await replaced_by_another(bench, make_user, make_client)
    version = (await admin.get(path)).json()["version"]
    await admin.patch(path, json={"status": "active", "version": version})
    now = utcnow()
    await take_in(bench, "page.changed", now)
    rules = await bench.session.scalars(
        select(Automation)
        .where(Automation.event_type == "page.changed", Automation.next_due_at.is_not(None))
        .execution_options(populate_existing=True)
    )
    assert len(list(rules)) == 1


async def test_a_carer_whose_person_left_can_be_replaced(
    bench: Bench, make_user: Any, make_client: Any
) -> None:
    admin = bench.people.admin
    user, other = await second_admin(make_user, make_client)
    space = (await admin.post("/api/spaces", json={"name": "O", "kind": "open"})).json()
    await set_up(other, space["id"])
    r = await admin.post(f"/api/admin/users/{user.id}/deactivate")
    assert r.is_success, r.text
    await take_in(bench, "page.changed", utcnow())
    rule = await rule_of(bench, "page.changed")
    assert rule.next_due_at is not None
    await fire_next(bench.session, rule.next_due_at + timedelta(seconds=1))
    await bench.session.refresh(rule)
    assert rule.state == "paused"  # nobody works here any more
    care = (await admin.get(f"/api/spaces/{space['id']}/care")).json()
    r = await admin.post(f"/api/spaces/{space['id']}/care", json={"mode": "write"})
    assert r.status_code == 201, (care["carer"], r.text)


async def test_an_agent_out_of_the_space_keeps_it_no_more(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "T", "kind": "team"})).json()
    agent = (await set_up(admin, space["id"]))["carer"]["agent_id"]
    r = await admin.delete(f"/api/spaces/{space['id']}/members/agent/{agent}")
    assert r.is_success, r.text
    r = await admin.post(f"/api/spaces/{space['id']}/care", json={"mode": "write"})
    assert r.status_code == 201, r.text


async def test_a_carer_that_asks_each_time_does_not_write_itself(
    bench: Bench, alice_space: Any
) -> None:
    alice = bench.people.alice
    agent = (await set_up(alice, alice_space["id"]))["carer"]["agent_id"]
    version = (await alice.get(f"/api/agents/{agent}")).json()["version"]
    r = await alice.patch(f"/api/agents/{agent}", json={"autonomous": False, "version": version})
    assert r.is_success, r.text
    care = (await alice.get(f"/api/spaces/{alice_space['id']}/care")).json()
    assert care["carer"]["mode"] != "write"  # every write of its tasks waits for a release


async def test_a_locked_page_of_that_name_leaves_no_double(bench: Bench, alice_space: Any) -> None:
    alice, sid = bench.people.alice, alice_space["id"]
    made = await publish(alice, await new_page(alice, sid, "Quellen", content_md="geheim"))
    r = await alice.put(
        f"/api/pages/{made['id']}/ai-lock", json={"no_ai": True, "version": made["version"]}
    )
    assert r.is_success, r.text
    refused = await alice.post(f"/api/spaces/{sid}/care", json={"mode": "write"})
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "wiki_care.page_locked")


def test_both_languages_name_the_same_ids() -> None:
    assert texts.of("de").working.count("{") == texts.of("en").working.count("{") == 2


async def test_the_sources_page_names_its_files(bench: Bench, alice_space: Any) -> None:
    """The weekly check looks for sources not taken in yet."""
    alice, sid = bench.people.alice, alice_space["id"]
    await set_up(alice, sid)
    sources = (await pages_of(bench, sid))["Quellen"]
    file = await _uploaded(alice, {"id": str(sources.id)}, "a.txt", b"Bienen tanzen.")
    rule = await rule_of(bench, None)
    assert rule.next_due_at is not None
    await fire_next(bench.session, rule.next_due_at + timedelta(seconds=1))
    bench.stub.state.replies.extend(
        [
            call("list_tree", space_id=sid),
            call("read_page", page_id=str(sources.id)),
            {"content": "Geprüft."},
        ]
    )
    assert await bench.run_next() == "completed"
    assert file["id"] in " ".join(await results(bench))


async def test_what_is_proposed_already_is_not_proposed_again(
    bench: Bench, alice_space: Any
) -> None:
    alice, sid = bench.people.alice, alice_space["id"]
    await set_up(alice, sid, "propose")
    again = call("propose_new_page", space_id=sid, title="Bienen", content_md="x", reason="r")
    for title in ("A", "B"):
        await publish(alice, await new_page(alice, sid, title, content_md="x"))
        await take_in(bench, "page.changed", utcnow() + timedelta(hours=len(title)))
        await woken(bench)
        bench.stub.state.replies.extend([again, {"content": "Vorgeschlagen."}])
        assert await bench.run_next() == "completed"
    items = (await alice.get(f"/api/spaces/{sid}/proposals")).json()["items"]
    assert len([p for p in items if p["title"] == "Bienen"]) == 1


async def test_it_starts_by_itself_where_every_page_was_there(bench: Bench) -> None:
    admin = bench.people.admin
    space = (await admin.post("/api/spaces", json={"name": "T", "kind": "team"})).json()
    for title in texts.of("en").titles.values():
        await publish(admin, await new_page(admin, space["id"], title))
    await set_up(admin, space["id"])
    bench.stub.state.replies.append({"content": "Geprüft."})
    assert await bench.run_next() == "completed"


async def test_it_gets_no_tool_that_writes_elsewhere(bench: Bench, alice_space: Any) -> None:
    alice = bench.people.alice
    agent = (await set_up(alice, alice_space["id"]))["carer"]["agent_id"]
    tools = (await alice.get(f"/api/agents/{agent}/tools")).json()
    writing = {
        t["name"] for t in tools["tools"] if t["effect"] != "read" and t["effective"] != "block"
    }
    assert writing == {
        "create_page",
        "update_page",
        "propose_new_page",
        "propose_page_change",
        "update_memory",
    }
