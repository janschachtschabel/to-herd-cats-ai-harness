"""Review of plan M10 task 18, finding R18-1: the AI policy of the space of one of the
asking person's own events must count for where the run's content may go (decision 20:
every calendar tool notes the space of every event it returns, so the strictest policy
holds). An own event's space outside the run's scope is not noted at all, so what was
read where only `local` is allowed goes to an `external` server."""

from app.modules.agents.run_models import StopReason
from app.modules.agents.toolbox.external import POLICY_REFUSED
from app.modules.ai.models import AiPolicy
from tests.factories_agent_calendar import event_in, invite_to, own_event, team
from tests.factories_connectors import PERSONAL as MY_CONNECTORS
from tests.factories_connectors import make_connector
from tests.factories_external import (
    Ext,
    call,
    ext,  # noqa: F401
)
from tests.factories_personal import pending
from tests.factories_spaces import MakeSpace, personal_space_of

WEEK = {"start": "2026-11-22T00:00:00Z", "end": "2026-11-29T00:00:00Z"}


async def _asks_and_searches(ext: Ext) -> None:  # noqa: F811
    """Alice's run lists her events and then calls the `external` server; what it read
    may only stay `local`, so the server gets no call and no release is asked."""
    bench = ext.bench
    name = await ext.name("search_issues")
    bench.stub.state.replies.extend(
        [call("list_events", **WEEK), call(name, q="Vertraulich"), {"content": "Erledigt."}]
    )
    await bench.say("Such das")
    result = await bench.run_next()
    events = await ext.tool_events()
    assert "Vertraulich" in events[0]["text"] and events[0]["read"]["personal"] is True
    assert ext.stub.state.calls == []
    assert await pending(bench.people.alice) == []  # nothing to release: it is refused
    assert result == StopReason.COMPLETED
    assert events[-1]["text"] == POLICY_REFUSED


async def test_an_own_calendars_policy_counts_for_the_strictest_policy(
    ext: Ext,  # noqa: F811
) -> None:
    """Her personal space allows only `local` (the model's connection is `local`); the
    server takes her own connector, so under the mark its call needs no release: only
    the policy stands between her calendar and the `external` server."""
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
    await _asks_and_searches(ext)


async def test_an_attended_events_space_counts_for_the_strictest_policy(
    ext: Ext,  # noqa: F811
    make_space: MakeSpace,
) -> None:
    """A team neither she nor the agent belongs to, that allows only `local`: she is
    invited to one of its events."""
    bench = ext.bench
    await bench.locate("local")
    await ext.grant(search_issues="allow")
    other = await team(bench, make_space, members=("bob",), agent_joins=False, name="Fremd")
    invited = await event_in(bench, other.calendar, "bob", title="Vertraulich")
    await invite_to(bench, invited, "bob", "alice")
    other.space.ai_policy = AiPolicy.RESTRICTED
    other.space.allowed_locations = ["local"]
    await bench.session.flush()
    await _asks_and_searches(ext)
