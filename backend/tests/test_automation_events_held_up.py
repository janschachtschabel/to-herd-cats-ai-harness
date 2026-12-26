"""Only a term that starts a run takes the events that wait with a rule: held up by an
open run, a reached budget, a paused agent or a closed place, they go on waiting and
reach a later run. The rule looks again now and then, logs the same skip once, and
what waits stays bounded."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select
from uuid_utils.compat import uuid7

from app.core.outbox import Event
from app.modules.agents.models import Agent, AgentStatus
from app.modules.ai.models import BudgetScope
from app.modules.automations import event_rules
from app.modules.automations import runs as automation_runs
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.event_rules import on_event
from app.modules.automations.firing import fire_next
from app.modules.automations.models import Automation, FiringOutcome
from tests.factories_automations import T0, finish_runs, firings, reload, ruled, runs_of
from tests.factories_writing import Work, events
from tests.test_ai_budget_check import budget
from tests.test_ai_budgets import use
from tests.test_automation_events import QUIET, _channel, take_in
from tests.test_automation_watching import CHANGED, END, due, watching, write


async def outcomes(work: Work, rule: Automation) -> list[str]:
    return [f.outcome for f in await firings(work.bench.session, rule.id)]


async def told(work: Work, rule: Automation) -> int:
    """How many events the rule's newest run was told of."""
    run = (await runs_of(work.bench.session, rule.id))[-1]
    given = await automation_runs.assignment(work.bench.session, rule.org_id, run.id)
    assert given is not None and given.event is not None
    return given.event.count


async def look(work: Work, rule: Automation) -> Any:
    """The due loop at the moment the rule is due next; that moment."""
    at = await due(work, rule)
    assert at is not None, "nothing waits any more"
    await fire_next(work.bench.session, at)
    return at


async def new_ticket(work: Work, at: datetime) -> list[str]:
    await work.ticket()
    event = Event.of((await events(work.bench.session, "ticket.created"))[-1])
    return await on_event(work.bench.session, event, at)


async def test_changes_during_an_open_run_reach_a_later_run(work: Work) -> None:
    bench = work.bench
    rule = await watching(work)
    page_id = await work.page()
    await take_in(bench, CHANGED, T0)
    await fire_next(bench.session, END)
    assert len(await runs_of(bench.session, rule.id)) == 1
    # The run is still open: it waits for a release or an answer.
    await write(work, page_id, "zwei")
    await take_in(bench, CHANGED, END + timedelta(minutes=1))
    looks = [await look(work, rule) for _ in range(5)]
    quiet = timedelta(seconds=rule.quiet_seconds or 0)
    assert [b - a for a, b in zip(looks, looks[1:], strict=False)] == [quiet] * 4  # no busy loop
    assert await outcomes(work, rule) == ["started", "skipped_busy"]  # one row for the open run
    await finish_runs(bench.session)
    await look(work, rule)
    assert await outcomes(work, rule) == ["started", "skipped_busy", "started"]
    assert await told(work, rule) == 1
    assert await due(work, rule) is None


async def test_tickets_made_while_a_run_is_open_reach_a_later_run(work: Work) -> None:
    """The same for a kind that fires at once (a mail's ticket goes this way too)."""
    bench = work.bench
    rule = await ruled(bench, await _channel(work))
    assert await new_ticket(work, T0) == ["started"]
    assert await new_ticket(work, T0 + timedelta(hours=1)) == ["skipped_busy"]
    assert await new_ticket(work, T0 + timedelta(hours=1, seconds=5)) == []  # its quiet time
    assert await new_ticket(work, T0 + timedelta(hours=2)) == []  # looked, held up as before
    assert await outcomes(work, rule) == ["started", "skipped_busy"]
    await finish_runs(bench.session)
    await look(work, rule)
    assert (await outcomes(work, rule))[-1] == "started"
    assert await told(work, rule) == 3


async def test_a_reached_budget_is_looked_at_again_the_next_day(work: Work) -> None:
    bench = work.bench
    rule = await ruled(bench, await _channel(work))
    await budget(bench, BudgetScope.AGENT, tokens_per_day=100)
    await use(bench, agent=True)  # today, more than the limit
    at = datetime.now(UTC).replace(hour=9, minute=0, second=0, microsecond=0)
    midnight = at.replace(hour=0) + timedelta(days=1)
    assert await new_ticket(work, at) == ["skipped_budget"]
    assert await due(work, rule) == midnight
    assert await new_ticket(work, at + timedelta(hours=1)) == []
    assert await due(work, rule) == midnight
    assert await fire_next(bench.session, midnight - timedelta(seconds=1)) is None
    assert await outcomes(work, rule) == ["skipped_budget"]
    await look(work, rule)
    assert await outcomes(work, rule) == ["skipped_budget", "started"]
    assert await told(work, rule) == 2


async def test_what_waits_with_a_paused_agent_reaches_it_later(work: Work) -> None:
    bench = work.bench
    rule = await ruled(bench, await _channel(work))
    agent = await bench.session.get(Agent, rule.agent_id)
    assert agent is not None
    agent.status = AgentStatus.PAUSED
    await bench.session.flush()
    assert await new_ticket(work, T0) == ["skipped_paused_agent"]
    await look(work, rule)
    assert await outcomes(work, rule) == ["skipped_paused_agent"]
    agent.status = AgentStatus.ACTIVE
    await look(work, rule)
    assert await outcomes(work, rule) == ["skipped_paused_agent", "started"]


async def test_only_the_newest_go_on_waiting(work: Work, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(event_rules, "MAX_WAITING", 3)
    bench = work.bench
    rule = await ruled(bench, await _channel(work))
    assert await new_ticket(work, T0) == ["started"]
    ids = [uuid7() for _ in range(5)]
    bench.session.add_all(
        AutomationEvent(
            org_id=rule.org_id,
            automation_id=rule.id,
            event_id=event_id,
            subject_id=uuid.uuid4(),
            ids={},
            depth=0,
        )
        for event_id in ids
    )
    rule.next_due_at = T0 + timedelta(seconds=QUIET)
    await bench.session.flush()
    fired = await fire_next(bench.session, rule.next_due_at)
    assert fired is not None and fired.outcome == FiringOutcome.SKIPPED_BUSY
    waiting = select(AutomationEvent.event_id).where(AutomationEvent.firing_id.is_(None))
    assert set(await bench.session.scalars(waiting)) == set(ids[2:])
    taken = select(func.count()).where(AutomationEvent.firing_id.is_not(None))
    assert await bench.session.scalar(taken) == 1  # what the open run was told stays
    assert (await reload(bench.session, rule.id)).next_due_at is not None
