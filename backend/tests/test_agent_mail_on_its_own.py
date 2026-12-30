"""Jan, 30 Dec 2026: an agent sends mail without asking only where whoever owns the
mailbox opened it to that (`mailbox.agents_send`), and only an agent that works on its
own and has no entry `confirm`; any other send waits for the release as before."""

from typing import Any

import pytest

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.agents.run_models import StopReason
from app.modules.mail.draft_models import DraftState
from app.modules.spaces.repository import SpaceRepository
from tests.factories_agent_mail import MailBench
from tests.factories_agent_mail_writing import (
    _mail_stubs,
    ask,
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
    team_box,
)
from tests.factories_spaces import MakeSpace

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def _switch(client: Any, box_id: object, expect: int = 200, **fields: bool) -> Any:
    listed = (await client.get("/api/mailboxes")).json()["items"]
    version = next(b["version"] for b in listed if b["id"] == str(box_id))
    r = await client.patch(f"/api/mailboxes/{box_id}", json={"version": version, **fields})
    assert r.status_code == expect, r.text
    return r.json()


async def _ready(m: MailBench) -> None:
    await level(m, 4)
    m.bench.agent.autonomous = True
    await m.bench.session.flush()


async def test_from_an_opened_mailbox_it_sends_without_asking(mail_bench: MailBench) -> None:
    m = mail_bench
    await _ready(m)
    assert (await _switch(m.bench.people.alice, m.id, agents_send=True))["agents_send"] is True
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id)) == StopReason.COMPLETED
    assert len(sent(m)) == 1 and await pending(m.bench.people.alice) == []
    (row,) = await drafts(m)
    assert row.state == DraftState.SENT
    entry = (await entries(m, "send_mail"))[-1]  # the first says "unknown"
    assert not entry.get("failed")


@pytest.mark.parametrize("missing", ["mailbox", "autonomous", "entry"])
async def test_otherwise_it_waits_for_the_release(mail_bench: MailBench, missing: str) -> None:
    m = mail_bench
    await _ready(m)
    if missing != "mailbox":
        await _switch(m.bench.people.alice, m.id, agents_send=True)
    if missing == "autonomous":
        m.bench.agent.autonomous = False
        await m.bench.session.flush()
    if missing == "entry":
        await grant(m, "send_mail", "confirm")
    draft_id = await drafted(m)
    assert await ask(m, send_call(draft_id)) is None
    assert sent(m) == [] and len(await pending(m.bench.people.alice)) == 1


async def test_a_team_mailbox_is_opened_by_its_moderators(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m, alice = mail_bench, mail_bench.bench.people.alice
    await _ready(m)
    space, box = await team_box(m, make_space)  # she is an editor there
    await _switch(alice, box["id"], 403, agents_send=True)
    me = Principal.user(m.bench.people.users["alice"].id)
    await SpaceRepository(m.bench.session).set_member(space.id, me, SpaceRole.MODERATOR)
    await m.bench.session.flush()
    assert (await _switch(alice, box["id"], agents_send=True))["ai_access"] is False
    draft_id = await drafted(m, box["id"])
    assert await ask(m, send_call(draft_id)) == StopReason.COMPLETED
    assert len(sent(m)) == 1


async def test_a_personal_mailbox_closed_to_agents_is_closed_for_sending(
    mail_bench: MailBench,
) -> None:
    m, alice = mail_bench, mail_bench.bench.people.alice
    await _switch(alice, m.id, agents_send=True)
    closed = await _switch(alice, m.id, ai_access=False)
    assert (closed["ai_access"], closed["agents_send"]) == (False, False)
    refused = await _switch(alice, m.id, 422, agents_send=True)
    assert refused["error"]["code"] == "mailbox.agents_send_needs_access"
    both = await _switch(alice, m.id, ai_access=True, agents_send=True)
    assert both["agents_send"] is True
