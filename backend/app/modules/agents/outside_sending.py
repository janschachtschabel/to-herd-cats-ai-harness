"""What `outside_step.py` does for a tool that sends (`OutsideTool.begin`, plan M11
task 19: `send_mail`).

- `begun`: `begin` only for a call the person released, in a savepoint of the step's
  first transaction (a refusal undoes what it wrote and is the call's result). The
  release is settled here, not by the gate: `ran` once `begin` passed, `stale` when it
  refused (review M11 R19M-5).
- `on_its_own` (Jan, 30 Dec 2026): nobody is asked: the agent works on its own, whoever
  owns the mailbox opened it to that (`mailbox.agents_send`, `OutsideTool.unasked`), and
  the agent has no entry `confirm` for the tool. Every other check stays: the policy, a
  draft read, the caps. A call that has a release already keeps to it, and under the
  personal mark a space's mailbox still asks (`outside_step.py`).
- `sent`: the call and then its outcome written by `OutsideTool.settle` in a
  transaction of its own, before the run is judged again (review M11 R19M-1): a run
  cancelled, lost or past its deadline meanwhile still records what the provider
  answered. Both run shielded from the step's cut: once the mail is handed on, the
  step waits for the provider's answer (bounded by the provider's own deadlines) and
  its record before it ends. What `settle` wrote is counted (`OutsideTool.settled`)
  only after it committed (R19M-7). A worker that dies meanwhile writes nothing: its
  entry says the outcome is unknown, and so does the draft once it is stale."""

import asyncio
import time
from dataclasses import replace
from typing import Any

from app.core.outbox import caused_by
from app.modules.agents.approvals.gate import Passed, settle_left
from app.modules.agents.approvals.models import Approval, ApprovalOutcome
from app.modules.agents.approvals.repository import WaitedRepository
from app.modules.agents.executor_repository import RunSteps
from app.modules.agents.models import Agent
from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_models import STEP_LOCK_TIMEOUT_SECONDS, STEP_STATEMENT_TIMEOUT_SECONDS
from app.modules.agents.step_two_phase import Host
from app.modules.agents.toolbox.base import Grant, OutsideTool, Prepared, ToolContext, ToolSpec
from app.modules.agents.working import once_more
from app.runtime.loop import ToolResult

SOURCE = "host"
PASSED = frozenset({Passed.RELEASED, Passed.ON_ITS_OWN})
UNRELEASED = "Refused: this call sends only after the person's release of exactly it."


async def on_its_own(
    ctx: ToolContext, spec: ToolSpec, outside: OutsideTool, prepared: Prepared, agent: Agent
) -> bool:
    if outside.unasked is None or not outside.unasked(prepared) or not agent.autonomous:
        return False
    entries = await AgentRepository(ctx.session, ctx.run.org_id).tool_entries(agent.id)
    if entries.get(spec.name) == Grant.CONFIRM:
        return False
    assert ctx.call is not None
    waited = WaitedRepository(ctx.session, ctx.run.org_id)
    return await waited.for_call(Approval, ctx.run.id, ctx.call.step, ctx.call.id) is None


async def begun(ctx: ToolContext, outside: OutsideTool, prepared: Prepared, held: Passed) -> Any:
    assert outside.begin is not None and ctx.call is not None
    if held not in PASSED:
        return ToolResult(SOURCE, UNRELEASED, failed=True)
    savepoint = await ctx.session.begin_nested()
    began = await outside.begin(replace(ctx, released=held == Passed.RELEASED), prepared)
    if isinstance(began, ToolResult):
        await savepoint.rollback()
        await settle_left(ctx.session, ctx.run, ctx.call, ApprovalOutcome.STALE)
    else:
        await savepoint.commit()
        await settle_left(ctx.session, ctx.run, ctx.call, ApprovalOutcome.RAN)
    return began


async def sent(host: Host, outside: OutsideTool, prepared: Any) -> tuple[Any, int]:
    """The call's outcome and how long the provider took, its outcome settled."""
    task = asyncio.ensure_future(_send_and_settle(host, outside, prepared))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:  # the step's cut: the send and its record finish first
        await asyncio.wait([task])
        if not task.cancelled():
            task.exception()  # retrieved: the cut is what the step reports
        raise


async def _send_and_settle(host: Host, outside: OutsideTool, prepared: Any) -> tuple[Any, int]:
    started = time.perf_counter()
    outcome = await outside.call(prepared)
    duration_ms = round((time.perf_counter() - started) * 1000)
    if outside.settle is not None:
        await once_more(host.run, lambda: _settle(host, outside, prepared, outcome))
        if outside.settled is not None:
            outside.settled(outcome)
    return outcome, duration_ms


async def _settle(host: Host, outside: OutsideTool, prepared: Any, outcome: Any) -> None:
    assert outside.settle is not None
    async with host.unit() as session:
        steps = RunSteps(session, host.run.claimed)
        await steps.limit_time(STEP_LOCK_TIMEOUT_SECONDS, STEP_STATEMENT_TIMEOUT_SECONDS)
        with caused_by(host.run.claimed.id):
            await outside.settle(session, host.ref(), prepared, outcome)
