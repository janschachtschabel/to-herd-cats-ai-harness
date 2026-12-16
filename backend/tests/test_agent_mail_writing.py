"""Plan M11 task 19, decision 19's writing part, acceptance (b) second part: an agent
drafts a mail and sends it only after the person's release, exactly the version she
saw. Limits, scope and replies: `test_agent_mail_drafting.py`; the release's checks:
`test_agent_mail_release.py`."""

import pytest

from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import Grant
from app.modules.mail.draft_models import DraftState
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    TEXT,
    _mail_stubs,
    approval,
    ask,
    decide,
    draft_call,
    drafted,
    drafts,
    entries,
    go_on,
    grant,
    level,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    pending,
    secret_key,
    send_call,
    sent,
)
from tests.factories_drafts import draft_url

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def test_an_agents_draft_goes_out_only_after_release(mail_bench: MailBench) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)
    (row,) = await drafts(m)
    assert row.state == DraftState.DRAFT and row.author_type == "agent"
    assert row.run_id is not None and sent(m) == []  # drafting sends nothing
    (entry,) = await entries(m, "draft_mail")
    assert m.box["address"] not in entry["text"] and str(m.id) not in entry["text"]

    assert await ask(m, send_call(draft_id), text="Sende ihn") is None  # waits
    assert sent(m) == []
    (asked,) = await pending(m.bench.people.alice)
    await decide(m.bench.people.alice, asked, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    (mail,) = sent(m)
    assert TEXT.encode() in mail[2].replace(b"=\r\n", b"")
    (row,) = await drafts(m)
    assert row.state == DraftState.SENT
    send_entry = (await entries(m, "send_mail"))[-1]
    assert send_entry["text"].startswith("Sent:")

    # Rejected: nothing goes out.
    second = await drafted(m, subject="Zweites Angebot")
    assert await ask(m, send_call(second), text="Und den zweiten") is None
    (asked,) = await pending(m.bench.people.alice)
    await decide(m.bench.people.alice, asked, "reject")
    assert await go_on(m) == StopReason.COMPLETED
    assert len(sent(m)) == 1


@pytest.mark.parametrize("policy", ["allow", "confirm"])
async def test_send_mail_always_waits_for_a_release(mail_bench: MailBench, policy: str) -> None:
    m = mail_bench
    assert CATALOG["send_mail"].floor == Grant.CONFIRM and CATALOG["send_mail"].level == 4
    await level(m, 4)
    await grant(m, "send_mail", policy)
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    assert sent(m) == [] and len(await pending(m.bench.people.alice)) == 1


async def test_a_release_for_a_changed_draft_is_refused(mail_bench: MailBench) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    (asked,) = await pending(m.bench.people.alice)
    alice = m.bench.people.alice
    (row,) = await drafts(m)
    r = await alice.patch(draft_url(draft_id), json={"version": row.version, "text": "Anders"})
    assert r.status_code == 200, r.text
    await decide(alice, await approval(alice, asked["id"]), "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert sent(m) == []
    assert (await entries(m, "send_mail"))[-1]["text"].startswith("approval_stale")
    (row,) = await drafts(m)
    assert row.state == DraftState.DRAFT


async def test_the_person_asked_sees_exactly_the_bound_version_and_the_card_only_the_tools_name(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    alice = m.bench.people.alice
    (listed,) = await pending(alice)
    shown = await approval(alice, listed["id"])
    mail = shown["mail"]
    assert mail["stale"] is False and mail["text"] == TEXT and mail["subject"] == "Angebot"
    assert mail["sender"] == m.box["address"] and mail["label"] == m.box["label"]
    assert mail["to"] == [{"name": "Berta Beispiel", "address": "berta@example.test"}]
    assert shown["summary"] == f"send_mail: draft_id={draft_id}"
    # The card in the conversation names the tool alone.
    messages = await m.bench.messages()
    card = next(msg for msg in messages if msg.get("kind") == "approval")
    assert TEXT not in str(card) and "berta@" not in str(card)
    # Changed since: shown as stale, nothing of it.
    (row,) = await drafts(m)
    r = await alice.patch(draft_url(draft_id), json={"version": row.version, "subject": "Neu"})
    assert r.status_code == 200, r.text
    assert (await approval(alice, listed["id"]))["mail"] == {
        "stale": True,
        "mailbox_id": None,
        "label": None,
        "sender": None,
        "to": [],
        "cc": [],
        "subject": None,
        "text": None,
        "reply": False,
    }
    # Nobody else sees the mail.
    r = await m.bench.people.admin.get(f"/api/approvals/{listed['id']}")
    assert r.status_code in (200, 404)
    assert r.status_code == 404 or r.json()["mail"] is None


async def test_a_draft_that_is_not_open_is_a_tool_error_before_any_card(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)
    alice = m.bench.people.alice
    (row,) = await drafts(m)
    r = await alice.delete(draft_url(draft_id), params={"version": row.version})
    assert r.status_code == 204, r.text
    assert await ask(m, send_call(draft_id), text="Sende ihn") == StopReason.COMPLETED
    assert (await entries(m, "send_mail"))[-1]["text"] == "Refused (mail.draft_not_open)."
    assert await pending(alice) == [] and sent(m) == []


async def test_an_agent_below_level_four_is_not_offered_send_mail(mail_bench: MailBench) -> None:
    m = mail_bench
    await level(m, 3)
    assert await ask(m, draft_call(m.id)) == StopReason.COMPLETED
    offered = {t["function"]["name"] for t in m.bench.stub.state.log[-1].body["tools"]}
    assert "draft_mail" in offered and "send_mail" not in offered
    await level(m, 4)
    assert await ask(m, text="Noch einmal") == StopReason.COMPLETED
    offered = {t["function"]["name"] for t in m.bench.stub.state.log[-1].body["tools"]}
    assert "send_mail" in offered
