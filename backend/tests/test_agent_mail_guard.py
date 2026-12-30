"""What the review found about mail an agent sends unasked (30 Dec 2026): only while the
mailbox is open, only its own unchanged draft, marked as a machine's, and never a circle."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import update

from app.core.outbox import EventActor, emit
from app.core.principal import Principal
from app.modules.agents.run_models import StopReason
from app.modules.mail import draft_reach, sending
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.models import Mailbox
from app.modules.mail.unasked import SAME_RECIPIENT
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    _mail_stubs,
    ask,
    drafted,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    send_call,
    sent,
    team_box,
)
from tests.factories_automations import T0, ruled, runs_of
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.test_agent_mail_on_its_own import _ready, _switch
from tests.test_automation_events import take_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


@pytest.mark.parametrize("closed", ["agents_send", "ai_access"])
async def test_closed_between_the_gate_and_the_lock(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch, closed: str
) -> None:
    m = mail_bench
    await _ready(m)
    await _switch(m.bench.people.alice, m.id, agents_send=True)
    draft_id = await drafted(m)
    original = sending.begin

    async def begin(session: Any, *a: Any, **kw: Any) -> Any:  # her switch commits now
        off = (
            {"agents_send": False}
            if closed == "agents_send"
            else {"agents_send": False, "ai_access": False}
        )
        await session.execute(
            update(Mailbox).where(Mailbox.id == uuid.UUID(str(m.id))).values(**off)
        )
        return await original(session, *a, **kw)

    monkeypatch.setattr(sending, "begin", begin)
    await ask(m, send_call(draft_id))
    assert sent(m) == []


async def test_mails_of_other_runs_count_under_the_lock(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    await _ready(m)
    await _switch(m.bench.people.alice, m.id, agents_send=True)
    draft_id = await drafted(m)
    original = sending.begin

    async def begin(session: Any, *a: Any, **kw: Any) -> Any:  # other runs sent meanwhile
        draft = await session.get(MailDraft, uuid.UUID(str(draft_id)))
        same = {
            c.key: getattr(draft, c.key)
            for c in MailDraft.__table__.columns
            if c.key not in ("id", "message_id", "state", "sending_at", "ended_at")
        }
        now = draft_reach.CLOCK.now()
        for n in range(SAME_RECIPIENT):
            other = MailDraft(**same, message_id=f"<o{n}@example.test>")
            other.state, other.sending_at, other.ended_at = "sent", now, now
            session.add(other)
        await session.flush()
        return await original(session, *a, **kw)

    monkeypatch.setattr(sending, "begin", begin)
    await ask(m, send_call(draft_id))
    assert sent(m) == []


async def test_a_colleagues_unfinished_draft_is_not_sent_unasked(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m, people = mail_bench, mail_bench.bench.people
    await _ready(m)
    space, box = await team_box(m, make_space)
    await _switch(people.bob, box["id"], agents_send=True)
    r = await people.bob.post(
        f"/api/mailboxes/{box['id']}/drafts",
        json={
            "to": [{"name": "", "address": "kunde@example.test"}],
            "cc": [],
            "subject": "Kündigung",
            "text": "Entwurf, noch NICHT schicken",
        },
    )
    assert r.status_code == 201, r.text
    await ask(m, send_call(r.json()["id"]))
    assert sent(m) == [], sent(m)


async def test_what_an_agent_sends_by_itself_says_so(mail_bench: MailBench) -> None:
    m = mail_bench
    await _ready(m)
    await _switch(m.bench.people.alice, m.id, agents_send=True)
    await ask(m, send_call(await drafted(m)))
    assert b"auto-submitted" in sent(m)[0][2].lower()


async def test_a_mail_circle_ends_at_the_release(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m, bench, s = mail_bench, mail_bench.bench, mail_bench.bench.session
    await _ready(m)
    space, box = await team_box(m, make_space)
    await _switch(bench.people.bob, box["id"], agents_send=True)
    r = await bench.people.bob.post(f"/api/spaces/{space.id}/channels", json={"name": "post"})
    channel = uuid.UUID(r.json()["id"])
    ids = [await drafted(m, box["id"]) for _ in range(6)]
    rule = await ruled(bench, channel, "mail.received", instruction="Beantworte jede Mail.")
    ticket = await new_ticket(bench.people.alice, space.id, "Abwesend")
    for n in range(6):  # each: the out-of-office answer the intake put into the ticket
        await emit(
            s,
            type="mail.received",
            actor=EventActor(space.org_id, Principal.system()),
            space_id=space.id,
            subject_type="ticket",
            subject_id=uuid.UUID(ticket["id"]),
            payload={"ticket_id": ticket["id"]},
        )
        await take_in(bench, "mail.received", T0 + n * timedelta(minutes=30))
        bench.stub.state.replies.extend([send_call(ids[n]), {"content": "Beantwortet."}])
        ended = await bench.run_next()
        assert ended == (StopReason.COMPLETED if n < SAME_RECIPIENT else None)
        if ended is None:
            break
    assert len(sent(m)) == SAME_RECIPIENT and len(await runs_of(s, rule.id)) == n + 1
