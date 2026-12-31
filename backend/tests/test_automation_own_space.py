"""Design 2026-12-30, S2 and S5: a personal agent watches its owner's own space from her
direct messages: a page published or changed there and a file put down wake it."""

import uuid
from datetime import timedelta

from app.core.models_base import utcnow
from app.modules.automations.firing import fire_next
from app.modules.automations.models import EventType
from tests.factories_automations import runs_of
from tests.factories_wiki import new_page
from tests.factories_writing import Work
from tests.test_automation_api import make
from tests.test_automation_events import take_in
from tests.test_personal_agents import created, switch
from tests.test_wiki_attachments import _uploaded

WATCHED = (
    EventType.PAGE_PUBLISHED,
    EventType.PAGE_CHANGED,
    EventType.ATTACHMENT_UPLOADED,
)


async def test_what_changes_in_her_own_space_wakes_her_agent(work: Work) -> None:
    bench, alice = work.bench, work.bench.people.alice
    assert (await switch(bench, True)).status_code == 200
    pia = await created(alice, status="active")
    spaces = (await alice.get("/api/spaces")).json()["items"]
    own = next(s["id"] for s in spaces if s["kind"] == "personal")
    rules = {}
    for kind in WATCHED:
        rule = {"kind": "event", "event_type": kind.value, "watch_space_id": own}
        made = await make(
            alice,
            {
                "agent_id": pia["id"],
                "place": {"type": "dm"},
                "instruction": "Pflege mein Wiki.",
                "schedule": rule,
            },
        )
        rules[kind] = uuid.UUID(made["id"])
    page = await new_page(alice, own, "Notiz", content_md="eins")
    r = await alice.post(f"/api/pages/{page['id']}/publish", json={"version": page["version"]})
    assert r.status_code == 200, r.text
    changed = await alice.patch(
        f"/api/pages/{page['id']}", json={"content_md": "zwei", "version": r.json()["version"]}
    )
    assert changed.status_code == 200, changed.text
    await _uploaded(alice, page, "liste.txt", b"Milch und Brot")
    now = utcnow()
    for kind in WATCHED:
        await take_in(bench, kind.value, now)
    while await fire_next(bench.session, now + timedelta(hours=1)) is not None:
        pass  # changes are collected over the quiet time
    for kind, rule_id in rules.items():
        assert len(await runs_of(bench.session, rule_id)) == 1, kind
