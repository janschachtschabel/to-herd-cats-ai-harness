"""Plan M11 task 18, decision 20: what the outside mark does. From the mark on a run is
watched (`toolbox/policy.watched`): every tool whose effect is a write, level 2 too
(review R18-1: a ticket made, a comment, a memory page would carry the stranger's words
on without the mark), and every external tool that is `allow` waits for the asking
person's release; a proposal stays free (a person decides it anyway). The mark never
passes, not even over a lost worker. The accepted price: in a space with a team mailbox's intake, a run that only
lists tickets is marked too."""

from typing import Any

import pytest
from sqlalchemy import select

from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox.base import Effect, Grant, RemoteTool, ToolSpec
from app.modules.agents.toolbox.catalog import CATALOG
from app.modules.agents.toolbox.policy import UNWATCHED_LEVEL, watched
from app.modules.messaging.models import Message
from app.modules.proposals.models import PageProposal
from tests.factories_outside import outside_ticket
from tests.factories_personal import pending
from tests.factories_writing import Work, set_level
from tests.test_run_policy import call
from tests.test_run_replay import Crash, die_after, take_up_again
from tests.test_run_scope_places import channel_in

POSTED = "Antwort an alle"


def _external(spec: ToolSpec) -> ToolSpec:
    remote = RemoteTool(*(None,) * 4, False)  # type: ignore[arg-type]
    return ToolSpec("ext_x", "", spec.args, spec.run, 2, remote=remote, explicit=True)


def test_the_mark_watches_every_write_and_external_tools() -> None:
    for spec in CATALOG.values():
        outward = spec.level >= UNWATCHED_LEVEL or spec.effect == Effect.WRITE
        expected = Grant.CONFIRM if outward else Grant.ALLOW
        assert watched(Grant.ALLOW, spec, event_rule=False, outside=True) == expected
        assert watched(Grant.ALLOW, spec, event_rule=False) == Grant.ALLOW
    for name in ("create_ticket", "comment_ticket", "set_ticket_status", "update_memory"):
        assert CATALOG[name].level == 2  # the writes R18-1 found
        assert watched(Grant.ALLOW, CATALOG[name], event_rule=False, outside=True) == (
            Grant.CONFIRM
        )
        assert watched(Grant.ALLOW, CATALOG[name], event_rule=True) == Grant.ALLOW
    for name in ("propose_new_page", "propose_page_change", "propose_event"):
        assert watched(Grant.ALLOW, CATALOG[name], event_rule=False, outside=True) == (
            Grant.ALLOW
        )
    external = _external(CATALOG["search"])  # an external read: its words leave
    assert watched(Grant.ALLOW, external, event_rule=False, outside=True) == Grant.CONFIRM
    assert watched(Grant.BLOCK, external, event_rule=False, outside=True) == Grant.BLOCK


async def _posted(work: Work) -> list[str]:
    rows = await work.bench.session.scalars(select(Message.body_md))
    return [body for body in rows if body == POSTED]


async def _run(work: Work, *calls: dict[str, Any]) -> StopReason | None:
    bench = work.bench
    await set_level(bench, 3)
    bench.stub.state.replies.extend([*calls, {"content": "fertig"}])
    await bench.say("Mach das")
    return await bench.run_next()


async def _then_post(work: Work) -> dict[str, Any]:
    channel = await channel_in(work.bench, work.space)
    return call("post_message", conversation_id=str(channel.id), text=POSTED)


async def test_a_run_under_the_outside_mark_waits_before_any_write(work: Work) -> None:
    ticket = await outside_ticket(work)
    key = f"HC-{ticket['number']}"
    comment = call("comment_ticket", key=key, text="Danke, wir schauen")  # level 2: waits
    result = await _run(work, call("read_ticket", key=key), comment, await _then_post(work))
    assert result is None  # waits for her release
    [approval] = await pending(work.bench.people.alice)
    assert approval["tool"] == "comment_ticket"
    assert await _posted(work) == []
    comments = await work.bench.session.scalars(select(Message.body_md))
    assert "Danke, wir schauen" not in list(comments)


async def test_a_proposal_under_the_outside_mark_stays_free(work: Work) -> None:
    ticket = await outside_ticket(work)
    key = f"HC-{ticket['number']}"
    proposal = call(
        "propose_new_page",
        space_id=str(work.space.id),
        title="Antwortvorlage",
        content_md="Eine Vorlage.",
        reason="Aus der Anfrage",
    )
    result = await _run(work, call("read_ticket", key=key), proposal, await _then_post(work))
    assert result is None
    [approval] = await pending(work.bench.people.alice)
    assert approval["tool"] == "post_message"  # the proposal went through, the post waits
    assert await work.bench.session.scalar(select(PageProposal.id)) is not None


async def test_without_the_mark_the_same_run_posts_at_once(work: Work) -> None:
    ticket = await work.ticket("Anfrage")
    read = call("read_ticket", key=f"HC-{ticket['number']}")
    assert await _run(work, read, await _then_post(work)) == StopReason.COMPLETED
    assert await _posted(work) == [POSTED]
    assert await pending(work.bench.people.alice) == []


async def test_in_a_space_with_intake_a_run_that_lists_tickets_waits_before_writing_directly(
    work: Work,
) -> None:
    """The run only lists the space's tickets (no text read); one came by mail."""
    await outside_ticket(work, "Rückfrage per Mail")
    await work.ticket("Interne Aufgabe")
    listing = call("search_tickets", space_id=str(work.space.id))
    assert await _run(work, listing, await _then_post(work)) is None
    [approval] = await pending(work.bench.people.alice)
    assert approval["tool"] == "post_message"
    assert await _posted(work) == []


async def test_the_outside_mark_survives_a_lost_worker(
    work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    bench = work.bench
    ticket = await outside_ticket(work)
    await set_level(bench, 3)
    read = call("read_ticket", key=f"HC-{ticket['number']}")
    bench.stub.state.replies.extend([read, await _then_post(work), {"content": "fertig"}])
    await bench.say("Mach das")
    die_after(monkeypatch, "call_tool")
    with pytest.raises(Crash):
        await bench.run_next()
    monkeypatch.undo()
    assert await take_up_again(bench) is None  # the replayed mark still holds
    [approval] = await pending(bench.people.alice)
    assert approval["tool"] == "post_message"
    assert await _posted(work) == []
