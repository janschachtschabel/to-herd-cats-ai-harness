"""The fixes of the M11 task 19 review (`.superpowers/sdd/m11/review-task-19.md`,
rulings `rulings-19.md`) beyond the reviewer's own proofs
(`test_review_m11_task19.py`): a send's outcome recorded whatever became of the run
(R19M-1: a lost lease, the deadline), a refused `begin` settles its release `stale`
(R19M-5), the release view by member rights only (R19M-4) and naming the reply's
ticket (R19M-10), a run's draft in her own mailbox announced to her (R19M-6), the
send counted once after its commit (R19M-7) and audited with the run (R19M-8)."""

import time
import uuid
from typing import Any

import pytest
from sqlalchemy import select, update

from app.core.config import get_settings
from app.core.metrics import REGISTRY
from app.core.outbox import EventOutbox
from app.modules.agents.approvals.models import Approval, ApprovalOutcome
from app.modules.agents.models import Agent
from app.modules.agents.run_models import Run, StopReason
from app.modules.agents.toolbox import mail_send_tool
from app.modules.audit.models import AuditLog
from app.modules.mail import approval_view
from app.modules.mail.draft_models import DraftState
from tests.factories_agent_drive import call
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    BERTA,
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
from tests.factories_calendar import actor_of
from tests.factories_drafts import send
from tests.factories_spaces import MakeSpace
from tests.test_agent_mail_drafting import mail_ticket

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def asked_to_send(m: MailBench, mailbox: object = None, **fields: Any) -> dict[str, Any]:
    await level(m, 4)
    draft_id = await drafted(m, mailbox, **fields)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    (found,) = await pending(m.bench.people.alice)
    return found


async def outcome_of(m: MailBench, approval_id: object) -> str | None:
    found = await m.bench.session.scalar(
        select(Approval).where(Approval.id == approval_id).execution_options(populate_existing=True)
    )
    assert found is not None
    return found.outcome


async def test_a_send_that_went_out_is_recorded_though_the_lease_was_lost_meanwhile(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    await decide(m.bench.people.alice, found, "approve")
    real = mail_send_tool.transmit

    async def sent_while_another_takes_it(sendable: Any) -> Any:
        outcome = await real(sendable)
        await m.bench.session.execute(
            update(Run).where(Run.id == uuid.UUID(found["run_id"])).values(attempt=Run.attempt + 1)
        )
        return outcome

    monkeypatch.setattr(mail_send_tool, "transmit", sent_while_another_takes_it)
    assert await m.bench.run_next() is None  # lost
    assert len(sent(m)) == 1
    (row,) = await drafts(m)
    assert row.state == DraftState.SENT


async def test_a_send_that_went_out_is_recorded_though_the_deadline_cut_the_step(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    await decide(m.bench.people.alice, found, "approve")
    runtime = await m.bench.session.scalar(
        select(Agent.max_runtime_seconds).where(Agent.id == m.bench.agent.id)
    )
    assert runtime is not None
    shift = [0.0]
    real = mail_send_tool.transmit

    async def past_the_deadline(sendable: Any) -> Any:
        outcome = await real(sendable)
        shift[0] = runtime + 5.0  # the run's clock now past its deadline
        return outcome

    monkeypatch.setattr(mail_send_tool, "transmit", past_the_deadline)
    executor = m.bench.executor(clock=lambda: time.monotonic() + shift[0])
    assert await m.bench.run_next(executor) == StopReason.DEADLINE
    assert len(sent(m)) == 1
    (row,) = await drafts(m)
    assert row.state == DraftState.SENT


async def test_a_begin_the_mailbox_refuses_settles_the_release_stale_not_ran(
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
    assert (await entries(m, "send_mail"))[-1]["text"] == "Refused (mail.send_limited)."
    assert await outcome_of(m, found["id"]) == ApprovalOutcome.STALE


async def test_a_release_that_ran_is_settled_ran_and_its_send_audited_with_the_run(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    found = await asked_to_send(m)
    before = REGISTRY.get_sample_value("herd_mail_sends_total", {"outcome": "sent"}) or 0.0
    await decide(m.bench.people.alice, found, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert await outcome_of(m, found["id"]) == ApprovalOutcome.RAN
    after = REGISTRY.get_sample_value("herd_mail_sends_total", {"outcome": "sent"}) or 0.0
    assert after == before + 1  # counted once (R19M-7)
    (audit,) = await m.bench.session.scalars(select(AuditLog).where(AuditLog.action == "mail.sent"))
    assert audit.details["run_id"] == found["run_id"]
    assert audit.details["agent_id"] == str(m.bench.agent.id)
    assert set(audit.details) == {"mailbox_id", "recipients", "run_id", "agent_id"}


async def test_a_runs_draft_and_send_in_her_own_mailbox_are_announced_to_her(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    alice_id = str(m.bench.people.users["alice"].id)

    async def announced() -> list[dict[str, Any]]:
        rows = await m.bench.session.scalars(
            select(EventOutbox.payload).where(EventOutbox.type == "mail.changed")
        )
        return [p for p in rows if p.get("user_id") == alice_id and p["mailbox_id"] == m.id]

    found = await asked_to_send(m)
    made = len(await announced())
    assert made >= 1  # the draft the run made
    await decide(m.bench.people.alice, found, "approve")
    assert await go_on(m) == StopReason.COMPLETED
    assert len(await announced()) >= made + 2  # sending, then sent
    assert all(set(p) == {"mailbox_id", "user_id"} for p in await announced())


async def test_an_admin_outside_the_space_neither_reads_nor_releases_a_team_send(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    admin = m.bench.people.users["admin"]
    actor = await actor_of(m.bench.session, admin)
    assert not await approval_view.may_send(m.bench.session, actor, uuid.UUID(box["id"]))
    found = await asked_to_send(m, box["id"])
    assert (await approval(m.bench.people.alice, found["id"]))["mail"]["stale"] is False


async def test_the_release_names_the_ticket_a_reply_answers(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space, box = await team_box(m, make_space)
    ticket = await mail_ticket(m, space.id, box["id"])
    await level(m, 4)
    reply = call("draft_mail", to=[BERTA], text="Gern.", reply_to_ticket=ticket["key"])
    assert await ask(m, reply) == StopReason.COMPLETED
    (row,) = await drafts(m, box["id"])
    assert await ask(m, send_call(row.id), text="Sende ihn") is None
    (found,) = await pending(m.bench.people.alice)
    mail = (await approval(m.bench.people.alice, found["id"]))["mail"]
    assert mail["reply"] is True and mail["reply_ticket"] == ticket["key"]


async def test_a_reply_without_a_ticket_says_only_that_it_is_one(mail_bench: MailBench) -> None:
    m = mail_bench
    found = await asked_to_send(m, in_reply_to="<anfrage-1@kunde.example>")
    mail = (await approval(m.bench.people.alice, found["id"]))["mail"]
    assert mail["reply"] is True and mail["reply_ticket"] is None
    assert "anfrage-1" not in str(mail)
