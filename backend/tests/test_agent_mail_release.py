"""Plan M11 task 19: who may release an agent's `send_mail`, what makes a release stale,
the limits a run's sending keeps (its cap, the mailbox's), a lost worker and a run
that read a restricted space."""

from typing import Any

import pytest

from app.core.config import get_settings
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents import outside_step
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import mail_send_tool
from app.modules.agents.toolbox.mail_writing import POLICY_REFUSED
from app.modules.ai.models import AiPolicy
from app.modules.mail.draft_models import DraftState
from app.modules.spaces.repository import SpaceRepository
from tests.factories_agent_drive import call
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    _mail_stubs,
    approval,
    ask,
    decide,
    drafted,
    drafts,
    entries,
    go_on,
    level,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    pending,
    secret_key,
    send_call,
    sent,
    team_box,
)
from tests.factories_drafts import send
from tests.factories_integrations import switch_on
from tests.factories_mail import PASSWORD
from tests.factories_mailboxes import row
from tests.factories_spaces import MakeSpace
from tests.test_run_policy import space_with_page
from tests.test_run_replay import Crash, take_up_again

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def asked_to_send(m: MailBench, mailbox: object = None) -> dict[str, Any]:
    """The run drafted into `mailbox` (her own unless named) and waits for her release."""
    await level(m, 4)
    draft_id = await drafted(m, mailbox)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    (found,) = await pending(m.bench.people.alice)
    return found


async def test_releasing_a_personal_mailboxs_send_needs_its_owner(mail_bench: MailBench) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    body = {"decision": "approve", "version": found["version"]}
    r = await m.bench.people.bob.post(f"/api/approvals/{found['id']}/decide", json=body)
    assert r.status_code in (403, 404)
    await switch_on(m.bench.people.admin, drive=None, mail=False)  # no mail.connect now
    assert (await approval(m.bench.people.alice, found["id"]))["mail"]["stale"] is True
    refused = await decide(m.bench.people.alice, found, "approve", expect=403)
    assert refused["error"]["code"] == "approval.not_permitted"
    assert sent(m) == []


async def test_releasing_a_team_send_needs_mail_send_there(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    found = await asked_to_send(m, box["id"])
    assert found["summary"].startswith("send_mail: draft_id=")
    alice_principal = Principal.user(m.bench.people.users["alice"].id)
    await SpaceRepository(m.bench.session).set_member(space.id, alice_principal, SpaceRole.VIEWER)
    await m.bench.session.flush()
    refused = await decide(m.bench.people.alice, found, "approve", expect=403)
    assert refused["error"]["code"] == "approval.not_permitted"
    await SpaceRepository(m.bench.session).set_member(space.id, alice_principal, SpaceRole.EDITOR)
    await m.bench.session.flush()
    await decide(m.bench.people.alice, found, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert len(sent(m)) == 1


async def test_a_release_is_stale_after_the_mailboxs_server_or_secret_changed(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    alice = m.bench.people.alice
    box = await row(m.bench.session, m.id)
    assert box is not None
    before = box.route_version
    r = await alice.patch(
        f"/api/mailboxes/{m.id}", json={"version": box.version, "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    box = await row(m.bench.session, m.id)
    assert box is not None and box.route_version == before + 1
    assert (await approval(alice, found["id"]))["mail"]["stale"] is True
    await decide(alice, await approval(alice, found["id"]), "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert sent(m) == []
    assert (await entries(m, "send_mail"))[-1]["text"].startswith("approval_stale")


async def test_a_lost_worker_never_sends_twice(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    await decide(m.bench.people.alice, found, "approve")
    real = mail_send_tool.transmit

    async def sent_then_lost(sendable: Any) -> Any:
        await real(sendable)
        raise Crash  # the worker dies before the outcome is recorded

    monkeypatch.setattr(mail_send_tool, "transmit", sent_then_lost)
    with pytest.raises(Crash):
        await m.bench.run_next()
    assert len(sent(m)) == 1
    (row,) = await drafts(m)
    assert row.state == DraftState.SENDING
    monkeypatch.setattr(mail_send_tool, "transmit", real)
    assert await take_up_again(m.bench) == StopReason.COMPLETED
    assert len(sent(m)) == 1  # replayed: the outcome is unknown, never sent again
    last = (await entries(m, "send_mail"))[-1]
    assert last["text"] == mail_send_tool.UNKNOWN
    (row,) = await drafts(m)
    assert row.state == DraftState.SENDING  # reads `unknown` once SEND_STALE passed


async def test_the_run_sends_at_most_its_cap(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    monkeypatch.setattr(get_settings(), "mail_max_sends_per_run", 1)
    await level(m, 4)
    first, second = await drafted(m), await drafted(m, subject="Zwei")
    replies = (send_call(first), send_call(second))
    assert await ask(m, *replies, text="Sende beide") is None
    (found,) = await pending(m.bench.people.alice)
    await decide(m.bench.people.alice, found, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert len(sent(m)) == 1 and await pending(m.bench.people.alice) == []
    last = (await entries(m, "send_mail"))[-1]
    assert last["text"].startswith("mail.sends_exhausted:")


async def test_the_mailboxs_limits_hold_for_runs(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    monkeypatch.setattr(get_settings(), "mail_send_per_day", 1)
    await level(m, 4)
    by_hand = await drafted(m, subject="Von Hand")
    alice = m.bench.people.alice
    row = next(d for d in await drafts(m) if str(d.id) == by_hand)
    await send(alice, {"id": by_hand, "version": row.version})
    found = await asked_to_send(m)
    await decide(alice, found, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert len(sent(m)) == 1
    assert (await entries(m, "send_mail"))[-1]["text"] == "Refused (mail.send_limited)."
    assert [d.state for d in await drafts(m)] == [DraftState.SENT, DraftState.DRAFT]


async def test_a_run_that_read_a_restricted_space_drafts_and_sends_nothing(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)  # before it read anything
    await m.bench.locate("local")
    _, page = await space_with_page(m.bench, make_space, AiPolicy.RESTRICTED, ["eu", "local"])
    replies = (
        call("read_page", page_id=page["id"]),
        call("draft_mail", mailbox_id=m.id, to=[], subject="x", text="y"),
        send_call(draft_id),
    )
    assert await ask(m, *replies, text="Lies und sende") == StopReason.COMPLETED
    drafting = (await entries(m, "draft_mail"))[-1]
    sending = (await entries(m, "send_mail"))[-1]
    assert drafting["text"] == POLICY_REFUSED
    assert sending["text"] == outside_step.POLICY_REFUSED
    assert await pending(m.bench.people.alice) == [] and sent(m) == []
    assert len(await drafts(m)) == 1
