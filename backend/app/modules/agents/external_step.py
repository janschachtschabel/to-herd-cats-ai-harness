"""An external tool's call in a run (plan M8 decisions 8 and 9; `step_host.py` hands
it here). No transaction is open while the remote server answers.

1. The step's first transaction, the run's row locked as in every step: the run is
   still this take-up's and not asked to stop, the tool still granted as it is now (its
   class read afresh: a tool turned `write` since the take-up needs level 4 and a
   release; module review M8 1, finding 6), the person and
   the agent still allowed together (`step_checks.py`). What the run has read may go
   to the server's data location (the strictest current policy of every space read,
   as before a model call); if not, the call is refused with `POLICY_REFUSED` as its
   result. The tool is still callable and its credential at hand
   (`ToolCaller.prepare`: the server's shared connector, or the asking person's own;
   the secret lives only in the endpoint's headers, never in the journal). A write
   tool passes the release of the asking person (`approvals/gate.py`: waiting,
   rejected and stale end the step as for any tool). Once the run carries the
   personal mark (`Reads.personal`), so does a read tool of any server it does not
   use with the asking person's own connector (a shared connector, or none): what it
   sends may carry what only that person may read, so that person releases the exact
   arguments (in an automation's or an event rule's run: its owner, `run.user_id`;
   module review M8 1, finding 3). Under the mark that release is personal (its card
   says that what is released can be read by others now or later), and so is a write
   tool's through her own connector: what it writes leaves the system (module review
   M8 5, L3). A run that has sent
   `HERD_MCP_MAX_CALLS_PER_RUN` calls sends no more (`CALL_LIMIT` as the result).
   Then, before anything is sent, the call's `run_event` with `OUTCOME_UNKNOWN` as its
   result, committed.
2. The call (`calls.execute`): the server lists its tools again and the tool is
   called only as approved; through the egress guard, with a deadline and a cap.
3. A second transaction records the real result as a second `run_event` for the
   same call (the journal keeps the later one), or marks the tool `changed` or
   `missing` when the server listed it otherwise. A result through the asking
   person's own connector marks the run (`Reads.personal`, journaled with the result
   as `read.personal`): from then on it writes nothing others may read
   (`toolbox/writing.carries_draft`). A failure, the placeholder and a shared
   connector's result carry no mark.

A take-up after a lost worker replays the first entry: the model learns that the
outcome is unknown, and the call is never sent again on its own, read or write (a
write tool's release is used up: `ran`). A second transaction that runs out of time
leaves that same entry as the result. A call that fails before anything is sent
(unavailable, not connected, refused by the policy, beyond the cap) records its
failure as the result in the first transaction and settles its release `stale`.

Every call counts once in `herd_external_tool_calls_total` after its step committed
(`external_metrics.py`); a step that waits for a release counts when it runs again.
A call sent and then cut by the run's deadline (or the worker's end) before its answer
was recorded counts as `unknown` (module review M8 1, finding 14).
"""

import asyncio
import time
import uuid
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db_errors import is_timeout
from app.core.outbox import caused_by
from app.mcp.client import Refused
from app.modules.agents.approvals.gate import Passed, gate, settle_left
from app.modules.agents.approvals.models import ApprovalOutcome
from app.modules.agents.executor_repository import RunSteps
from app.modules.agents.external_metrics import CallOutcome, count, outcome_of
from app.modules.agents.external_repository import SENT, sent_calls
from app.modules.agents.run_models import STEP_STATEMENT_TIMEOUT_SECONDS, Run
from app.modules.agents.step_checks import (
    granted,
    location_of,
    owned,
    policy_allows,
    run_actor_now,
)
from app.modules.agents.step_records import tool_content
from app.modules.agents.step_two_phase import Host, write_entry
from app.modules.agents.toolbox import external
from app.modules.agents.toolbox.base import CallRef, ToolContext, ToolSpec, Wait
from app.modules.agents.toolbox.policy import Grant
from app.modules.agents.working import once_more
from app.modules.ai.models import DataLocation
from app.modules.mcp_servers import schema_view
from app.modules.mcp_servers.calls import PreparedCall, ToolCaller, UntrustedResult, execute
from app.modules.mcp_servers.errors import ExternalToolError, ToolUnavailable
from app.modules.mcp_servers.models import ConnectorUse, McpServer
from app.modules.mcp_servers.repository import ServerRepository, ToolRepository
from app.runtime.loop import ToolCall, ToolResult

type Outcome = UntrustedResult | Refused | ExternalToolError


@dataclass(frozen=True, slots=True)
class _Ended:
    """Nothing was sent: the result recorded in the first transaction, and why."""

    result: ToolResult
    outcome: CallOutcome


@dataclass(frozen=True, slots=True)
class _Sending:
    prepared: PreparedCall
    arguments: dict[str, Any]
    placeholder: ToolResult
    personal: bool  # through the asking person's own connector


async def call_external(
    host: Host, step: int, call: ToolCall, args: BaseModel, spec: ToolSpec
) -> ToolResult | Wait:
    writes = spec.remote is not None and spec.remote.writes
    first = await once_more(host.run, lambda: _before(host, step, call, args, spec))
    if isinstance(first, _Ended):
        count(first.outcome, writes=writes)
        return first.result
    if not isinstance(first, _Sending):
        return first  # waits for a release
    try:
        outcome, duration_ms = await _send(first)
        result = await once_more(
            host.run, lambda: _after(host, step, call, args, spec, first, outcome, duration_ms)
        )
    except asyncio.CancelledError:  # the run's deadline cut it: sent, its answer unrecorded
        count(CallOutcome.UNKNOWN, writes=writes)
        raise
    except Exception as exc:
        if is_timeout(exc):  # the call was sent: its first entry stands
            count(CallOutcome.UNKNOWN, writes=writes)
            return first.placeholder
        raise
    count(outcome_of(outcome), writes=writes)
    return result


async def _send(first: _Sending) -> tuple[Outcome, int]:
    started = time.perf_counter()
    outcome: Outcome
    try:
        outcome = await execute(first.prepared, first.arguments)
    except ExternalToolError as error:
        outcome = error
    return outcome, round((time.perf_counter() - started) * 1000)


async def _before(
    host: Host, step: int, call: ToolCall, args: BaseModel, spec: ToolSpec
) -> _Ended | Wait | _Sending:
    assert spec.remote is not None
    async with host.unit() as session:
        statement = min(STEP_STATEMENT_TIMEOUT_SECONDS, host.seconds_left())
        steps, run, agent = await owned(session, host.run, statement)
        claimed = host.run.claimed
        server = await ServerRepository(session, claimed.org_id).get(spec.remote.server_id)
        spec = await _as_now(session, claimed.org_id, spec, server)
        remote = spec.remote
        assert remote is not None
        grant = await granted(session, host.run, agent, spec)
        actor = await run_actor_now(session, host.run, agent)
        refused = CallOutcome.REFUSED
        if server is not None and not await policy_allows(
            session, host.run, DataLocation(server.data_location)
        ):
            kept = await _refuse(host, steps, run, step, call, args, external.refused(remote))
            return _Ended(kept, refused)
        limit = get_settings().mcp_max_calls_per_run
        if await sent_calls(session, claimed.org_id, claimed.id) >= limit:
            capped = external.limited(remote, limit)
            return _Ended(
                await _refuse(host, steps, run, step, call, args, capped), CallOutcome.LIMITED
            )
        try:
            prepared = await ToolCaller(session).prepare(
                claimed.org_id, remote.server_id, remote.tool_name, on_behalf_of=claimed.user_id
            )
        except ExternalToolError as error:
            failed = external.failure_of(remote, error)
            kept = await _refuse(host, steps, run, step, call, args, failed)
            return _Ended(kept, outcome_of(error))
        location = await location_of(steps, host.run)
        ctx = ToolContext(
            session, actor, location, host.run.reads, host.ref(), CallRef(step, call.id)
        )
        hers = server is not None and server.connector_scope == ConnectorUse.PERSONAL
        reads = host.run.reads
        marked = reads.personal and not hers  # what it sends leaves the person's hands
        owed = reads.personal and (remote.writes or not hers)  # a write: always (L3)
        held: ToolResult | Wait | Passed | None = None
        if grant == Grant.CONFIRM or remote.writes or marked:  # a write tool: always
            with caused_by(run.id):
                held = await gate(ctx, spec, args, personal=owed)
        if isinstance(held, Wait):
            await steps.wait(run, held.until)
            return held
        if isinstance(held, ToolResult):  # the release was rejected or is stale
            return _Ended(await _record(host, steps, run, step, call, args, held), refused)
        placeholder = external.unknown_outcome(remote)
        await _record(host, steps, run, step, call, args, placeholder, sent=True)
        return _Sending(prepared, args.model_dump(mode="json"), placeholder, hers)


async def _as_now(
    session: AsyncSession, org_id: uuid.UUID, spec: ToolSpec, server: McpServer | None
) -> ToolSpec:
    """The tool as it is now (its class may have changed since the take-up, module
    review M8 1, finding 6): judged, released and called as that."""
    assert spec.remote is not None
    tool = await ToolRepository(session, org_id).get(spec.remote.server_id, spec.remote.tool_id)
    if tool is None or server is None:
        return spec  # `ToolCaller.prepare` finds it gone
    return external.spec_of(tool, server, schema_view.view(tool.input_schema))


async def _after(
    host: Host,
    step: int,
    call: ToolCall,
    args: BaseModel,
    spec: ToolSpec,
    first: _Sending,
    outcome: Outcome,
    duration_ms: int,
) -> ToolResult:
    remote = spec.remote
    assert remote is not None
    async with host.unit() as session:
        steps, run, _ = await owned(session, host.run)
        if isinstance(outcome, Refused):
            await ToolCaller(session).note_refusal(first.prepared, outcome.listed)
            gone = ToolUnavailable("missing" if outcome.listed is None else "changed")
            result = external.failure_of(remote, gone)
        elif isinstance(outcome, ExternalToolError):
            result = external.failure_of(remote, outcome)
        else:
            result = external.result_of(remote, outcome)
        personal = first.personal and isinstance(outcome, UntrustedResult)
        if personal:  # the run's memory as recorded (a retry restores it)
            host.run.reads.personal = True
        return await _record(
            host, steps, run, step, call, args, result, duration_ms, personal=personal
        )


async def _refuse(
    host: Host,
    steps: RunSteps,
    run: Run,
    step: int,
    call: ToolCall,
    args: BaseModel,
    result: ToolResult,
) -> ToolResult:
    """A call refused before the gate: its release, if it had one, is `stale` (AU4-3)."""
    ref = CallRef(step, call.id)
    await settle_left(steps.session, host.ref(), ref, ApprovalOutcome.STALE)
    return await _record(host, steps, run, step, call, args, result)


async def _record(
    host: Host,
    steps: RunSteps,
    run: Run,
    step: int,
    call: ToolCall,
    args: BaseModel,
    result: ToolResult,
    duration_ms: int = 0,
    *,
    personal: bool = False,
    sent: bool = False,
) -> ToolResult:
    """`sent`: the entry recorded before the call went out (`SENT`, what the per-run
    cap counts); every entry of an external call says whether it is that one."""
    content = tool_content(step, call, args, result, duration_ms, personal=personal)
    content[SENT] = sent
    await write_entry(host, steps, run, content)
    return result
