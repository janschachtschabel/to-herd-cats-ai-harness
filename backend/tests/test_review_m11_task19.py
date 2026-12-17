"""Review of plan M11 task 19 (agents draft and send mail): proofs of the findings
R19M-1.. of `.superpowers/sdd/m11/review-task-19.md`. Each fails now and should pass
after its fix."""

from typing import Any

import pytest
from sqlalchemy import select

from app.modules.agents.approvals.models import Approval
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import mail_send_tool
from app.modules.agents.toolbox.mail_writing import DraftMailArgs, draft_mail
from app.modules.audit.models import AuditLog
from app.modules.mail.draft_models import DraftState
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    _mail_stubs,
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
from tests.factories_spaces import MakeSpace
from tests.test_run_scope_places import channel_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def asked_to_send(m: MailBench, mailbox: object = None) -> dict[str, Any]:
    await level(m, 4)
    draft_id = await drafted(m, mailbox)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    (found,) = await pending(m.bench.people.alice)
    return found


async def test_a_send_that_went_out_is_recorded_though_the_run_was_cancelled_meanwhile(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R19M-1: she releases the mail and presses "Stop" while it goes out. The server
    took the mail; the draft must say `sent` (and the audit `mail.sent`), not stay
    `sending` and read `unknown` with "Erneut senden" offered."""
    m = mail_bench
    found = await asked_to_send(m)
    alice = m.bench.people.alice
    await decide(alice, found, "approve")
    real = mail_send_tool.transmit

    async def sent_while_she_cancels(sendable: Any) -> Any:
        outcome = await real(sendable)
        r = await alice.post(f"/api/runs/{found['run_id']}/cancel")
        assert r.status_code == 200, r.text
        return outcome

    monkeypatch.setattr(mail_send_tool, "transmit", sent_while_she_cancels)
    assert await m.bench.run_next() == StopReason.CANCELLED
    assert len(sent(m)) == 1  # it went out
    (row,) = await drafts(m)
    assert row.state == DraftState.SENT
    audited = await m.bench.session.scalars(
        select(AuditLog.action).where(AuditLog.action == "mail.sent")
    )
    assert list(audited) == ["mail.sent"]


async def test_the_list_of_mailboxes_never_names_a_team_mailboxs_address(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    """R19M-2: `sendable()` is id and label, never an address (decision 19). A team
    mailbox connected without a label has its address as its label (R11-3); in a
    channel the model reads it and repeats it to readers without `mail.read`."""
    m = mail_bench
    space, box = await team_box(m, make_space)
    assert box["label"] == box["address"]  # connected without a label
    ctx = await m.ctx((await channel_in(m.bench, space)).id)
    listed = await draft_mail(ctx, DraftMailArgs.model_validate({"text": "Hallo"}))
    assert f"mailbox id={box['id']}" in listed.text
    assert box["address"] not in listed.text


async def test_a_release_whose_draft_she_sent_herself_is_settled(mail_bench: MailBench) -> None:
    """R19M-3: she releases, then sends the draft by hand before the run goes on. The
    call is refused (`mail.draft_not_open`) before the gate, so the approval stays
    `approved` with no outcome for ever: her card says it is still being carried out."""
    m = mail_bench
    found = await asked_to_send(m)
    alice = m.bench.people.alice
    await decide(alice, found, "approve")
    (row,) = await drafts(m)
    await send(alice, {"id": str(row.id), "version": row.version})
    assert await go_on(m) == StopReason.COMPLETED
    assert (await entries(m, "send_mail"))[-1]["text"] == "Refused (mail.draft_not_open)."
    assert len(sent(m)) == 1  # hers
    approval = await m.bench.session.scalar(
        select(Approval).where(Approval.id == found["id"]).execution_options(populate_existing=True)
    )
    assert approval is not None and approval.outcome is not None
