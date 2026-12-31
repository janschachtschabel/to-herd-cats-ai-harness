"""Rules about messages in channels (design 2026-12-30, S5): a person's message in the
rule's channel starts its run; the run answers in the message's thread, or says nothing
at all (`HEARTBEAT_OK`). A rule in the owner's DM hears the channels of the space it
watches, or one of them. Agents' and the timeline's messages start nothing, nor one that
asked the agent itself."""

import json
import uuid
from datetime import timedelta
from typing import Any

from app.core.principal import Principal
from app.modules.agents.run_models import StopReason
from app.modules.spaces.models import AiPolicy, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_automations import T0, finish_runs, firings, ruled, runs_of
from tests.factories_tools import call
from tests.factories_writing import Work, events, messages_in
from tests.test_automation_api import BASE, body, make, refused
from tests.test_automation_events import QUIET, _channel, _first_turn, take_in

RULE = {"kind": "event", "event_type": "message.posted"}


async def _join(work: Work, who: str = "alice") -> None:
    person = work.bench.people.users[who]
    await SpaceRepository(work.bench.session).set_member(
        work.space.id, Principal.user(person.id), SpaceRole.MODERATOR
    )


async def _say(work: Work, channel: object, text: str, **more: Any) -> str:
    url = f"/api/conversations/{channel}/messages"
    r = await work.admin.post(url, json={"body_md": text, **more})
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


async def _instructions(work: Work) -> str:
    log = work.bench.stub.state.log
    sent = next(r.body for r in reversed(log) if r.path.endswith("/completions"))
    return str(sent["messages"][0]["content"])


async def test_a_message_starts_a_run_that_answers_in_its_thread(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    rule = await ruled(bench, channel, "message.posted", instruction="Beantworte Fragen.")
    said = await _say(work, channel, "Wo steht GEHEIM die Urlaubsregel?")
    await take_in(bench, "message.created", T0)
    [run] = await runs_of(bench.session, rule.id)
    assert run.conversation_id == channel
    bench.stub.state.replies.append({"content": "Im Wiki."})
    assert await bench.run_next() == StopReason.COMPLETED
    turn = _first_turn(bench)
    assert f"channel_id: {channel}" in turn and f"message_id: {said}" in turn
    assert f"thread_id: {said}" in turn and "GEHEIM" not in turn
    assert "HEARTBEAT_OK" in await _instructions(work)
    posted = await messages_in(bench.session, channel)
    assert [(m.body_md, m.parent_id) for m in posted if m.author_type == "agent"] == [
        ("Im Wiki.", uuid.UUID(said))
    ]
    assert [m for m in posted if m.author_type == "system"] == []


async def test_nothing_to_say_leaves_no_trace(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    rule = await ruled(bench, channel, "message.posted")
    await _say(work, channel, "Mahlzeit")
    await take_in(bench, "message.created", T0)
    bench.stub.state.replies.append({"content": "HEARTBEAT_OK"})
    assert await bench.run_next() == StopReason.COMPLETED
    assert len(await messages_in(bench.session, channel)) == 1
    [logged] = await firings(bench.session, rule.id)
    assert logged.heartbeat_ok


async def test_messages_of_several_threads_are_answered_in_the_terms_own(work: Work) -> None:
    from app.modules.automations.event_rules import fire_waiting
    from tests.factories_automations import reload

    bench, channel = work.bench, await _channel(work)
    rule = await ruled(bench, channel, "message.posted")
    await _say(work, channel, "eins")
    await take_in(bench, "message.created", T0)
    await finish_runs(bench.session)
    for text in ("zwei", "drei"):
        await _say(work, channel, text)
        await take_in(bench, "message.created", T0 + timedelta(seconds=10))
    rule = await reload(bench.session, rule.id)
    await fire_waiting(bench.session, rule, T0 + timedelta(seconds=QUIET))
    bench.stub.state.replies.append({"content": "Zu beidem."})
    assert await bench.run_next() == StopReason.COMPLETED
    posted = await messages_in(bench.session, channel)
    [entry] = [m for m in posted if m.author_type == "system"]
    assert json.loads(entry.body_md)["automation_id"] == str(rule.id)
    assert [m.parent_id for m in posted if m.body_md == "Zu beidem."] == [entry.id]


async def test_agents_the_timeline_and_a_mention_start_nothing(work: Work) -> None:
    bench, channel, other = work.bench, await _channel(work), await _channel(work, "anderswo")
    rule = await ruled(bench, channel, "message.posted")
    await _say(work, other, "in einem anderen Kanal")
    await take_in(bench, "message.created", T0)
    await _say(work, channel, "@Agent hilf", mentions=[str(bench.agent.id)])
    await take_in(bench, "message.created", T0)
    assert await runs_of(bench.session, rule.id) == []
    bench.stub.state.replies.append({"content": "Gern."})
    assert await bench.run_next() == StopReason.COMPLETED  # the mention's own run
    await take_in(bench, "message.created", T0)  # the agent's answer
    await work.page()  # its timeline's entry is no message
    assert await runs_of(bench.session, rule.id) == []


async def test_a_space_closed_to_ai_starts_nothing(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    work.space.ai_policy = AiPolicy.NONE
    await bench.session.flush()
    rule = await ruled(bench, channel, "message.posted")
    await _say(work, channel, "Hallo")
    await take_in(bench, "message.created", T0)
    assert await runs_of(bench.session, rule.id) == []


async def test_a_rule_in_the_dm_hears_the_spaces_channels_or_one(work: Work) -> None:
    alice, bench = work.bench.people.alice, work.bench
    await _join(work)
    one, two = await _channel(work, "eins"), await _channel(work, "zwei")
    watch = {**RULE, "watch_space_id": str(work.space.id)}
    every = await make(alice, body(work, {"type": "dm"}, watch))
    only = await make(alice, body(work, {"type": "dm"}, {**watch, "channel_id": str(one)}))
    assert every["channel"] is None
    assert only["channel"] == {"id": str(one), "name": "eins"}
    await _say(work, two, "Hallo zwei")
    await take_in(bench, "message.created", T0)
    assert len(await runs_of(bench.session, uuid.UUID(every["id"]))) == 1
    assert await runs_of(bench.session, uuid.UUID(only["id"])) == []
    await _say(work, one, "Hallo eins")
    await take_in(bench, "message.created", T0)
    assert len(await runs_of(bench.session, uuid.UUID(only["id"]))) == 1


async def test_where_a_rule_about_messages_may_stand(work: Work) -> None:
    alice = work.bench.people.alice
    await _join(work)
    watch = {**RULE, "watch_space_id": str(work.space.id)}
    for channel_id in (uuid.uuid4(), work.bench.dm_id):
        bad = body(work, {"type": "dm"}, {**watch, "channel_id": str(channel_id)})
        refused(await alice.post(BASE, json=bad), 422, "automation.invalid_filter")
    other_kind = {**watch, "event_type": "page.changed", "channel_id": str(await _channel(work))}
    bad = body(work, {"type": "dm"}, other_kind)
    refused(await alice.post(BASE, json=bad), 422, "automation.invalid_filter")
    ticket = {"type": "ticket", "ticket_number": (await work.ticket())["number"]}
    refused(
        await work.admin.post(BASE, json=body(work, ticket, RULE)), 422, "automation.invalid_place"
    )


async def test_a_run_in_the_dm_reads_the_channel(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    await _join(work)
    root = await _say(work, channel, "Wer kann helfen?")
    await _say(work, channel, "Ich!", parent_id=root)
    bench.stub.state.replies.extend(
        [
            call("read_channel", channel_id=str(channel), replies_to=root),
            call("read_channel", channel_id=str(bench.dm_id)),
            {"content": "Gelesen."},
        ]
    )
    await bench.say("Was steht im Kanal?")
    assert await bench.run_next() == StopReason.COMPLETED
    sent = bench.stub.state.log[-1].body["messages"]
    results = [m["content"] for m in sent if m["role"] == "tool"]
    assert "Wer kann helfen?" in results[0] and "Ich!" in results[0]
    assert "Was steht im Kanal?" not in results[1]


async def test_the_channel_of_a_closed_space_is_not_read(work: Work) -> None:
    bench, channel = work.bench, await _channel(work)
    await _join(work)
    await _say(work, channel, "Nur für Menschen")
    work.space.ai_policy = AiPolicy.NONE
    await bench.session.flush()
    bench.stub.state.replies.extend(
        [call("read_channel", channel_id=str(channel)), {"content": "Nichts."}]
    )
    await bench.say("Was steht im Kanal?")
    assert await bench.run_next() == StopReason.COMPLETED
    assert "Nur für Menschen" not in json.dumps(bench.stub.state.log[-1].body, ensure_ascii=False)
    assert await events(bench.session, "message.created")
