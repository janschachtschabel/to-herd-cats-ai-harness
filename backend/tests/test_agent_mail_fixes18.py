"""The fixes of review 18 (plan M11 task 18) on the mail tools: naming her mailboxes
marks the run personal and the journal keeps it (R18-3); an event rule's run never uses
what is hers, even where it sits alone with her (R18-4); the run view shows anyone but
the asker no mail text, and a run reads a Gmail mailbox through both tools, its access
renewed once Google refuses it (R18-5)."""

import json
from dataclasses import replace
from typing import Any

from sqlalchemy import select

from app.modules.agents.journal import replay
from app.modules.agents.own_things import person_of
from app.modules.agents.run_models import Run, RunEvent, StopReason
from app.modules.agents.toolbox import mail_reading
from app.modules.spaces.models import Space
from tests.factories_agent_drive import call, tool_events, use
from tests.factories_agent_mail import (
    STRANGER,
    SUBJECT,
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    set_ai_access,
)
from tests.factories_automations import fire, placed
from tests.factories_mailboxes import connect_imap
from tests.factories_spaces import MakeSpace
from tests.test_agent_mail_runs import ask, mail_entries, read_it, team
from tests.test_run_scope_places import channel_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]

SECRETS = (STRANGER, SUBJECT, "fremd@example.test", "Fremde Person")


async def _second_box(m: MailBench) -> dict[str, Any]:
    alice = m.bench.people.alice
    box = await connect_imap(alice, m.stubs, address="zweite@example.test")
    return await set_ai_access(alice, box, True)


async def _personal_space(m: MailBench) -> Any:
    alice = m.bench.people.users["alice"]
    return await m.bench.session.scalar(select(Space.id).where(Space.owner_user_id == alice.id))


async def test_naming_her_mailboxes_in_her_automation_holds_its_answer_back(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    """R18-3: the list names her addresses (the labels); in her automation in a channel
    the run is marked and journaled so, and its answer there is held back."""
    m = mail_bench
    await _second_box(m)
    channel = await channel_in(m.bench, await team(m, make_space))
    await placed(m.bench, channel.id, owner="alice")
    await fire(m.bench)
    m.bench.stub.state.replies.extend(
        [call("search_mail", query="Rechnung"), {"content": "zweite@example.test"}]
    )
    assert await m.bench.run_next() == StopReason.POLICY_BLOCKED
    (entry,) = await mail_entries(m)
    assert entry["text"].startswith("Name one mailbox:") and m.searches() == 0
    assert entry["read"]["personal"] is True
    own = await _personal_space(m)
    assert str(own) in entry["read"]["own_spaces"]
    events = list(await m.bench.session.scalars(select(RunEvent).order_by(RunEvent.seq)))
    replayed = replay(events).reads
    assert replayed.personal and own in replayed.own_spaces  # a replay keeps the mark


async def test_listing_a_single_mailbox_is_no_answer_and_marks_nothing_twice(
    mail_bench: MailBench,
) -> None:
    """With one mailbox the search goes on: the mark comes with what it read."""
    m = mail_bench
    ctx = await m.ctx()
    found = await use(ctx, "search_mail", query="Rechnung")
    assert not found.failed and ctx.reads.personal and ctx.reads.outside


async def test_an_event_rules_run_never_uses_her_mailbox_even_alone_with_her(
    mail_bench: MailBench,
) -> None:
    """R18-4: `person_of` asks for an event rule first. A rule's run cannot be placed in
    her DM today (`automations/placing.check`); were it there, it reads nothing."""
    m = mail_bench
    alone = await m.ctx()  # her DM alone with the agent
    assert await person_of(alone) == m.bench.people.users["alice"].id
    ruled = replace(alone, run=replace(alone.run, event_rule=True))
    assert await person_of(ruled) is None
    result = await use(ruled, "read_mail", mailbox_id=m.id, remote_id=m.remote_id)
    assert result.text == mail_reading.NOT_FOUND and not ruled.reads.personal
    assert STRANGER not in result.text


async def test_the_run_view_shows_others_no_mail_text(mail_bench: MailBench) -> None:
    """R18-5 (plan M11 task 18's test list): the run read her mail; the agent's
    responsible person (an admin) sees its events redacted, she sees them whole."""
    m = mail_bench
    assert await ask(m, call("search_mail", query="Rechnung"), read_it(m)) == (StopReason.COMPLETED)
    run_id = (await m.bench.session.scalars(select(Run.id))).one()
    url = f"/api/runs/{run_id}/events"
    shown = await m.bench.people.admin.get(url, params={"limit": 100})
    assert shown.status_code == 200, shown.text
    assert shown.json()["items"]  # the run's events are there, redacted
    assert not any(s in shown.text for s in SECRETS)
    mine = await m.bench.people.alice.get(url, params={"limit": 100})
    assert mine.status_code == 200 and STRANGER in mine.text and SUBJECT in mine.text
    journal = json.dumps([e["text"] for e in await tool_events(m.bench)])
    assert STRANGER in journal
