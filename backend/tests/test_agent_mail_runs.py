"""Plan M11 task 18, decisions 19 and 20: the mail tools in real runs: the mail's text
reaches the model framed `<untrusted source="mail">`, the run is marked (personal,
from outside), a run that read a restricted space sends no search words, the run's
cap, and whose automation may read her mailbox. Direct calls:
`test_agent_mail_tools.py`."""

import json
from typing import Any

import pytest

from app.core.config import get_settings
from app.core.permissions import SpaceRole
from app.modules.agents import outside_step
from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox import mail_reading
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import Space, SpaceKind
from tests.factories_agent_drive import call, tool_events
from tests.factories_agent_mail import (
    STRANGER,
    MailBench,
    _mail_stubs,
    mail_bench,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.factories_automations import T0, fire, placed, ruled, runs_of
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.test_automation_events import take_in
from tests.test_run_policy import space_with_page
from tests.test_run_scope_places import channel_in

__all__ = ["_mail_stubs", "mail_bench", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def ask(m: MailBench, *replies: dict[str, Any], text: str = "Lies nach") -> Any:
    m.bench.stub.state.replies.extend([*replies, {"content": "Erledigt."}])
    await m.bench.say(text)
    return await m.bench.run_next()


def read_it(m: MailBench) -> dict[str, Any]:
    return call("read_mail", mailbox_id=m.id, remote_id=m.remote_id)


async def mail_entries(m: MailBench) -> list[dict[str, Any]]:
    return [e for e in await tool_events(m.bench) if e["name"] in {"read_mail", "search_mail"}]


async def team(m: MailBench, make_space: MakeSpace) -> Space:
    users = m.bench.people.users
    members = [(users[who], SpaceRole.EDITOR) for who in ("alice", "bob")]
    space = await make_space(SpaceKind.TEAM, members=members)
    await m.bench.join(space)
    return space


async def test_mail_reaches_the_model_framed_as_untrusted_and_marks_the_run(
    mail_bench: MailBench,
) -> None:
    m = mail_bench
    assert await ask(m, call("search_mail", query="Rechnung"), read_it(m)) == StopReason.COMPLETED
    sent = json.dumps(m.bench.stub.state.log[-1].body["messages"])
    assert '<untrusted source=\\"mail\\"' in sent and STRANGER in sent
    search, read = await mail_entries(m)
    assert search["outside"] == "mail" and read["outside"] == "mail"
    # The first read marks the run; the journal notes it once.
    assert search["read"]["personal"] is True and search["read"]["outside"] is True
    assert m.searches() == 1


async def test_a_run_that_read_a_restricted_space_sends_no_search_words(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    await m.bench.locate("local")
    _, page = await space_with_page(m.bench, make_space, AiPolicy.RESTRICTED, ["eu", "local"])
    replies = (call("read_page", page_id=page["id"]), call("search_mail", query="Kennwort"))
    assert await ask(m, *replies) == StopReason.COMPLETED
    (entry,) = await mail_entries(m)
    assert entry["text"] == outside_step.POLICY_REFUSED and "outside" not in entry
    assert m.searches() == 0
    # Reading one mail sends no words of the model: it goes on.
    assert await ask(m, read_it(m), text="Und die Mail?") == StopReason.COMPLETED
    assert STRANGER in (await mail_entries(m))[-1]["text"]


async def test_the_run_stops_reading_at_its_cap(
    mail_bench: MailBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = mail_bench
    monkeypatch.setattr(get_settings(), "mail_max_reads_per_run", 2)
    replies = [read_it(m), call("search_mail", query="Rechnung"), read_it(m)]
    assert await ask(m, *replies, text="Lies dreimal") == StopReason.COMPLETED
    _, _, third = await mail_entries(m)
    assert third["text"].startswith("mail.reads_exhausted:") and "outside" not in third
    assert mail_reading.reads_limit() == 2


async def test_my_automation_reads_my_mailbox_under_the_personal_mark(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    channel = await channel_in(m.bench, await team(m, make_space))
    await placed(m.bench, channel.id, owner="alice")
    await fire(m.bench)
    m.bench.stub.state.replies.extend([read_it(m), {"content": "Erledigt."}])
    # Read, and marked: its answer in the channel, where others read, is held back.
    assert await m.bench.run_next() == StopReason.POLICY_BLOCKED
    (entry,) = await mail_entries(m)
    assert STRANGER in entry["text"] and entry["read"]["personal"] is True


async def test_another_owners_automation_never_reads_my_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    channel = await channel_in(m.bench, await team(m, make_space))
    await placed(m.bench, channel.id, owner="bob")
    await fire(m.bench)
    m.bench.stub.state.replies.extend([read_it(m), {"content": "Erledigt."}])
    assert await m.bench.run_next() == StopReason.COMPLETED
    (entry,) = await mail_entries(m)
    assert entry["text"] == mail_reading.NOT_FOUND and STRANGER not in entry["text"]


async def test_an_event_rules_run_never_reads_my_mailbox(
    mail_bench: MailBench, make_space: MakeSpace
) -> None:
    m = mail_bench
    space = await team(m, make_space)
    channel = await channel_in(m.bench, space)
    rule = await ruled(m.bench, channel.id, owner="alice")
    await new_ticket(m.bench.people.alice, space.id, "Neu")
    await take_in(m.bench, "ticket.created", T0)
    [run] = await runs_of(m.bench.session, rule.id)
    assert run.user_id == m.bench.people.users["alice"].id  # hers, yet not for her alone
    m.bench.stub.state.replies.extend([read_it(m), {"content": "Erledigt."}])
    assert await m.bench.run_next() == StopReason.COMPLETED
    (entry,) = await mail_entries(m)
    assert entry["text"] == mail_reading.NOT_FOUND
