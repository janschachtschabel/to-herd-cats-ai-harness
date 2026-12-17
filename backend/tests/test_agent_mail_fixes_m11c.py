"""The fixes of the M11c module review (`.superpowers/sdd/m11/review-m11c.md`):
a `draft_mail` call that only lists the mailboxes asks no release under `confirm`
(RM11C-1), and a send the provider accepted whose record timed out tells the model
it may have gone out, never that nothing was kept (RM11C-3)."""

from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.agents.approvals.models import Approval
from app.modules.agents.run_models import StopReason
from app.modules.agents.step_records import TOOL_TIMED_OUT
from app.modules.mail import sending
from app.modules.mail.draft_models import DraftState
from tests.factories_agent_drive import call
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    _mail_stubs,
    ask,
    decide,
    drafted,
    drafts,
    entries,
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

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


class _StatementTimeout(Exception):
    sqlstate = "57014"  # as asyncpg names a statement that ran past its bound


async def approvals(m: MailBench) -> int:
    return int(await m.bench.session.scalar(select(func.count()).select_from(Approval)) or 0)


async def test_a_draft_mail_call_that_only_lists_mailboxes_asks_no_release_under_confirm(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    await level(m, 4)
    await grant(m, "draft_mail", "confirm")
    assert await ask(m, call("draft_mail"), text="Wohin kannst du schreiben?") == (
        StopReason.COMPLETED
    )
    (entry,) = await entries(m, "draft_mail")
    assert entry["text"].startswith("Name the mailbox") and m.id in entry["text"]
    assert await approvals(m) == 0 and await pending(m.bench.people.alice) == []
    assert await drafts(m) == []


async def test_a_draft_mail_call_with_a_mailbox_still_waits_for_its_release_under_confirm(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    await level(m, 4)
    await grant(m, "draft_mail", "confirm")
    body = call("draft_mail", mailbox_id=m.id, to=[], subject="Angebot", text="Hallo")
    assert await ask(m, body) is None  # waits
    assert len(await pending(m.bench.people.alice)) == 1 and await drafts(m) == []


async def test_a_send_whose_record_timed_out_tells_the_model_it_may_have_gone_out(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    await level(m, 4)
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id), text="Sende ihn") is None
    (found,) = await pending(m.bench.people.alice)
    await decide(m.bench.people.alice, found, "approve")

    async def too_slow(*args: Any, **kwargs: Any) -> Any:
        raise _StatementTimeout

    monkeypatch.setattr(sending, "finish", too_slow)
    assert await m.bench.run_next() == StopReason.COMPLETED
    assert len(sent(m)) == 1  # the provider took it
    text = (await entries(m, "send_mail"))[-1]["text"]
    assert text.startswith("mail.send_outcome_unknown") and "may have gone out" in text
    assert "draft or send it again" in text
    assert TOOL_TIMED_OUT not in m.bench.stub.state.texts()
    (row,) = await drafts(m)
    assert row.state == DraftState.SENDING  # reads `unknown` once stale: no second send
