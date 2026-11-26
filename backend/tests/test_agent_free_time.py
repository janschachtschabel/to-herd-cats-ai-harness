"""Plan M10 task 18: `find_free_time` gives free slots and each person's busy times,
never a title (not in its result, its journal or anything the model is sent), busy
despite a policy `none` (busy times are no content); refused where a guest reads
along; counted for the asking person's runs apart from her own queries, inside the
step's transaction."""

import json

import pytest
from sqlalchemy import select

from app.core.ratelimit import RateLimitHit
from app.modules.agents.run_models import EventKind, RunEvent, StopReason
from app.modules.agents.toolbox.calendar_free_time import GUESTS
from app.modules.ai.models import AiPolicy
from app.modules.calendars import freebusy
from tests.factories_agent_calendar import ctx_in, find_free_time, own_event, team
from tests.factories_agents import Bench
from tests.factories_external import call
from tests.factories_freebusy import (
    ask,
    limit_clock,  # noqa: F401
)
from tests.factories_spaces import MakeSpace, personal_space_of
from tests.test_run_scope_places import channel_in

SECRET = "GEHEIM"
DAY = {"start": "2026-11-23T00:00:00Z", "end": "2026-11-24T00:00:00Z"}


async def test_find_free_time_for_three_people_names_no_private_content(bench: Bench) -> None:
    """Alice, Bob and Carol: Bob's private event lies in a personal space whose policy
    is `none`, Carol's is private too; both are busy, neither title goes anywhere."""
    users = bench.people.users
    await own_event(bench, "bob", title=f"{SECRET}-Bob", visibility="private")
    await own_event(
        bench,
        "carol",
        title=f"{SECRET}-Carol",
        location=f"{SECRET}-Ort",
        starts_at="2026-11-23T13:00:00+01:00",
        ends_at="2026-11-23T14:30:00+01:00",
        visibility="private",
    )
    bobs = await personal_space_of(bench.session, users["bob"])
    bobs.ai_policy = AiPolicy.NONE
    await bench.session.flush()
    people = [str(users["bob"].id), str(users["carol"].id)]
    args = {**DAY, "people": people, "duration_minutes": 60, "time_zone": "Europe/Berlin"}
    bench.stub.state.replies.extend([call("find_free_time", **args), {"content": "Erledigt."}])
    await bench.say("Finde eine Stunde mit Bob und Carol")
    assert await bench.run_next() == StopReason.COMPLETED
    (event,) = await bench.session.scalars(
        select(RunEvent).where(RunEvent.kind == EventKind.TOOL_CALL)
    )
    text = event.content["text"]
    assert f"person id={users['bob'].id}: busy 2026-11-23 10:00–11:00" in text
    assert f"person id={users['carol'].id}: busy 2026-11-23 13:00–14:30" in text
    assert "you (the person who asked): busy never" in text
    assert "- 2026-11-23 09:00–10:00" in text and "- 2026-11-23 11:00–12:00" in text
    assert "- 2026-11-23 10:00" not in text  # Bob is busy then
    sent = json.dumps([entry.body for entry in bench.stub.state.log])
    assert SECRET not in json.dumps(event.content) and SECRET not in sent
    assert all(SECRET not in m["body_md"] for m in await bench.messages())


async def test_find_free_time_is_refused_where_a_guest_reads_along(
    bench: Bench, make_space: MakeSpace
) -> None:
    s = await team(bench, make_space, members=("alice", "gast"), name="Mit Gast")
    refused = await find_free_time(await ctx_in(bench, (await channel_in(bench, s.space)).id))
    assert refused.text == GUESTS and refused.failed
    without = await team(bench, make_space, name="Ohne Gast")
    ctx = await ctx_in(bench, (await channel_in(bench, without.space)).id)
    assert "free slots:" in (await find_free_time(ctx, bench.people.id("bob"))).text


async def test_find_free_time_counts_her_runs_apart_in_the_steps_transaction(
    bench: Bench,
    monkeypatch: pytest.MonkeyPatch,
    limit_clock: object,  # noqa: F811
) -> None:
    """Review R18-6: her agents' runs count together under her runs' own key
    (`RUN_LIMIT`), apart from her own queries (`LIMIT`): neither spends the other's
    share. The tool counts without a commit of its own (the step commits it with its
    journal entry); past the limit it says so by its code."""
    monkeypatch.setattr(freebusy, "LIMIT", 1)
    monkeypatch.setattr(freebusy, "RUN_LIMIT", 2)
    alice = bench.people.alice
    assert (await ask(alice, [bench.people.id("bob")])).status_code == 200
    assert (await ask(alice, [bench.people.id("bob")])).status_code == 429  # her own 1
    ctx = await ctx_in(bench)

    async def no_commit() -> None:
        raise AssertionError("a run's step commits, not the tool")

    with monkeypatch.context() as patched:
        patched.setattr(bench.session, "commit", no_commit)
        for _ in range(2):  # her runs' 2, untouched by her own queries
            assert "free slots:" in (await find_free_time(ctx, bench.people.id("bob"))).text
        limited = await find_free_time(ctx, bench.people.id("bob"))
    assert limited.text == "Refused: calendar.freebusy_limited" and limited.failed
    keys = await bench.session.scalars(
        select(RateLimitHit.key).where(RateLimitHit.key.like("long:freebusy%"))
    )
    principal = f"user:{bench.people.users['alice'].id}"
    assert sorted(set(keys)) == [f"long:freebusy-agent:{principal}", f"long:freebusy:{principal}"]
