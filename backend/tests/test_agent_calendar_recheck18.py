"""Re-check of plan M10 task 18's fix wave (`recheck-task-18.md`).

- RC18-1: the policy of the space of the asking person's own rows holds within one
  run (`Reads.own_spaces`), but not for the next run in the same conversation: its
  history window hands it the earlier answer (it is marked), nothing notes where that
  answer came from, and under the mark a read tool through her own connector needs no
  release. What was read where only `local` is allowed reaches the `external` server
  one message later.
- RC18-2: alone with her, `list_events` says how many of her own events the scope
  left out. A result that holds only a team's rows beside that count notes the team
  alone and is not hers alone: whoever else sees the run and reads the team reads the
  count, and the run may write it anywhere without her release.
- RC18-3: an address attendee whose display name is the address (a file's CN often
  is) is printed with it.
"""

from app.modules.agents.run_models import StopReason
from app.modules.agents.runs import ASKER_ONLY
from app.modules.ai.models import AiPolicy
from tests.factories_agent_calendar import (
    ctx_in,
    event_in,
    list_events,
    own_event,
    read_event,
    team,
)
from tests.factories_agents import Bench
from tests.factories_connectors import PERSONAL as MY_CONNECTORS
from tests.factories_connectors import make_connector
from tests.factories_external import (
    Ext,
    call,
    ext,  # noqa: F401
)
from tests.factories_invitations import invite
from tests.factories_spaces import MakeSpace, personal_space_of

WEEK = {"start": "2026-11-22T00:00:00Z", "end": "2026-11-29T00:00:00Z"}


async def test_her_own_calendars_policy_holds_for_the_next_run_too(
    ext: Ext,  # noqa: F811
) -> None:
    bench = ext.bench
    await bench.locate("local")
    await ext.patch_server(connector_scope="personal")
    await make_connector(bench.people.alice, MY_CONNECTORS, mcp_server_id=ext.server["id"])
    await ext.grant(search_issues="allow")
    await own_event(bench, title="Vertraulich")
    hers = await personal_space_of(bench.session, bench.people.users["alice"])
    hers.ai_policy = AiPolicy.RESTRICTED
    hers.allowed_locations = ["local"]
    await bench.session.flush()
    bench.stub.state.replies.extend([call("list_events", **WEEK), {"content": "Vertraulich."}])
    await bench.say("Was steht an?")
    assert await bench.run_next() == StopReason.COMPLETED
    name = await ext.name("search_issues")
    bench.stub.state.replies.extend([call(name, q="Vertraulich"), {"content": "Erledigt."}])
    await bench.say("Such das")
    assert await bench.run_next() == StopReason.COMPLETED
    assert ext.stub.state.calls == []  # her calendar's words never reach the server


async def test_the_count_of_her_left_out_events_is_hers_alone(
    bench: Bench, make_space: MakeSpace
) -> None:
    ours = await team(bench, make_space, name="Unser Team")
    await event_in(bench, ours.calendar, title="Planung")
    hidden = await team(bench, make_space, agent_joins=False, name="Q")
    await event_in(bench, hidden.calendar, title="Geheim")
    ctx = await ctx_in(bench)
    result = await list_events(ctx)
    assert "1 more of the person's own events" in result.text
    assert ctx.reads.personal or result.attrs.get(ASKER_ONLY)


async def test_an_address_given_as_a_name_is_not_shown(bench: Bench, make_space: MakeSpace) -> None:
    s = await team(bench, make_space, name="S")
    made = await event_in(bench, s.calendar, title="Planung")
    address = "zweite@example.org"
    await invite(
        bench.people.alice, {"id": made}, {"type": "email", "email": address, "name": address}
    )
    assert "@example.org" not in (await read_event(await ctx_in(bench), made)).text
