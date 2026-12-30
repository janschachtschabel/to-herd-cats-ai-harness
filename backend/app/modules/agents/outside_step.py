"""A tool that asks a provider in a run (plan M11 decision 23; `ToolSpec.outside`,
`step_host.py` hands it here): no transaction is open while the provider answers (I5).

1. The step's first transaction, the run's row locked as in every step: the run is
   still this take-up's and not asked to stop, the tool still granted, the person and
   the agent still allowed together (`step_checks.py`). A run that has asked the
   provider `OutsideTool.limit()` times (`family`, counted in the journal) asks no more
   (`READS_EXHAUSTED` as the result). A tool that sends words the model wrote (a
   search text, `sends_words`) asks only where everything the run read may go to
   `external` (`step_checks.policy_allows`, decision 22; else `POLICY_REFUSED`). Then
   the tool's `prepare` (rights, sight, the access as plain values; a refusal is its
   result). A tool on `confirm`, and under the personal mark a call that sends words
   through a space's connection, waits for the person's release of exactly these
   arguments (`approvals/gate.py`; under the mark the release is personal). A result
   recorded here (a refusal, a cap, an answer `prepare` gave without asking) is the
   call's entry, with what `prepare` marked the run (`Reads.personal`, `own_spaces`:
   a list of her mailboxes, review R18-3); asking writes nothing yet.
2. The call (`OutsideTool.call`) with no transaction open.
3. A second transaction (the run's row locked again, `Lost` if the run is no longer
   this take-up's) records the result `OutsideTool.record` makes, with the actor as it
   is now: what it read, as `tool_content` notes it, and `outside` (the family) on an
   entry whose call asked the provider, which the cap counts.

Reading calls are repeatable, so nothing is written before the call; a lost worker's
take-up finds no entry for the call and asks again (a committed entry is replayed and
never asked again, `journal.py`). A call that sends (`OutsideTool.begin`, task 19:
`send_mail`) keeps the external tools' rule instead (`external_step.py`): it always
waits for the person's release (a call the gate lets pass unreleased is refused),
`begin` runs after it in the first transaction, and the entry written then, before
the call and committed with it, says the outcome is unknown (`OutsideTool.unknown`);
it alone carries the family the cap counts (every send begun, refused ones too). A
lost worker's take-up replays it, so nothing is sent twice; a second transaction, or
the outcome's own record (`outside_sending.sent`), that runs out of time leaves it as
the result: the model hears the mail may have gone out, never that nothing was kept
(review M11c RM11C-3). Its outcome is written right after the call
(`outside_sending.sent`), whatever became of the run meanwhile.

A released call refused before it runs (the cap, the policy, `prepare`, a sending
tool's `begin`) settles its release `stale` (`approvals/gate.settle_left`, review M11
R19M-3): it never stays approved with no outcome."""

import time
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_errors import is_timeout
from app.core.outbox import caused_by
from app.modules.agents.approvals.gate import Passed, gate, settle_left
from app.modules.agents.approvals.models import ApprovalOutcome
from app.modules.agents.executor_repository import RunSteps
from app.modules.agents.models import Agent
from app.modules.agents.outside_sending import UNRELEASED, begun, on_its_own, sent
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.run_models import STEP_STATEMENT_TIMEOUT_SECONDS, EventKind, Run, RunEvent
from app.modules.agents.step_checks import (
    granted,
    location_of,
    owned,
    policy_allows,
    run_actor_now,
)
from app.modules.agents.step_records import Files, drive_new, drive_seen, tool_content
from app.modules.agents.step_two_phase import OUTSIDE, Host, write_entry, write_timed_out
from app.modules.agents.toolbox.base import (
    CallRef,
    OutsideTool,
    Prepared,
    ToolContext,
    ToolSpec,
    Wait,
)
from app.modules.agents.toolbox.policy import Grant
from app.modules.agents.working import once_more
from app.modules.ai.models import DataLocation
from app.runtime.loop import ToolCall, ToolResult

SOURCE = "host"
READS_EXHAUSTED = (
    "{family}.reads_exhausted: this run has asked {family} {limit} times, the most one "
    "run may; it was not asked again. Go on with what you have."
)
POLICY_REFUSED = (
    "policy_blocked: what this run has read may not go outside (the AI policy of a space "
    "read does not allow the data location external), so these words were not sent. "
    "Nothing was asked."
)
__all__ = ["OUTSIDE", "UNRELEASED", "asked", "call_outside"]


@dataclass(frozen=True, slots=True)
class _Asking:
    prepared: Any  # `prepare`'s, or what a sending tool's `begin` made of it
    placeholder: ToolResult | None = None  # a sending call's entry, written before it


async def call_outside(
    host: Host, step: int, call: ToolCall, args: BaseModel, spec: ToolSpec
) -> ToolResult | Wait:
    outside = spec.outside
    assert outside is not None
    first = await once_more(host.run, lambda: _before(host, step, call, args, spec, outside))
    if not isinstance(first, _Asking):
        return first
    if first.placeholder is not None:  # sent and settled whatever becomes of the run
        try:
            outcome, duration_ms = await sent(host, outside, first.prepared)
        except Exception as exc:  # handed on, its record timed out (review M11c RM11C-3)
            if is_timeout(exc):
                return first.placeholder
            raise
    else:
        started = time.perf_counter()
        outcome = await outside.call(first.prepared)
        duration_ms = round((time.perf_counter() - started) * 1000)
    try:
        return await once_more(
            host.run,
            lambda: _after(
                host, step, call, args, spec, outside, first.prepared, outcome, duration_ms
            ),
        )
    except Exception as exc:
        if not is_timeout(exc):
            raise
        if first.placeholder is not None:  # sent: its entry stands
            return first.placeholder
        if host.seconds_left() <= 0:
            raise
        family = outside.family  # asked: the cap counts it (review G2-3)
        return await once_more(host.run, lambda: write_timed_out(host, step, call, args, family))


async def asked(session: AsyncSession, run: Run, family: str) -> int:
    """How often the run has asked the family's provider (its entries marked so)."""
    stmt = (
        select(func.count())
        .select_from(RunEvent)
        .where(
            RunEvent.org_id == run.org_id,
            RunEvent.run_id == run.id,
            RunEvent.kind == EventKind.TOOL_CALL,
            RunEvent.content[OUTSIDE].astext == family,
        )
    )
    return int(await session.scalar(stmt) or 0)


async def _context(
    host: Host, session: AsyncSession, step: int, call: ToolCall, statement: float
) -> tuple[RunSteps, Run, ToolContext, Agent]:
    steps, run, agent = await owned(session, host.run, statement)
    actor = await run_actor_now(session, host.run, agent)
    location = await location_of(steps, host.run)
    ctx = ToolContext(session, actor, location, host.run.reads, host.ref(), CallRef(step, call.id))
    return steps, run, ctx, agent


async def _before(
    host: Host,
    step: int,
    call: ToolCall,
    args: BaseModel,
    spec: ToolSpec,
    outside: OutsideTool,
) -> _Asking | ToolResult | Wait:
    async with host.unit() as session:
        statement = min(STEP_STATEMENT_TIMEOUT_SECONDS, host.seconds_left())
        steps, run, ctx, agent = await _context(host, session, step, call, statement)
        grant = await granted(session, host.run, agent, spec)
        reads = host.run.reads
        limit = outside.limit()
        refusal: ToolResult | None = None
        if await asked(session, run, outside.family) >= limit:
            text = (outside.exhausted or READS_EXHAUSTED).format(family=outside.family, limit=limit)
            refusal = ToolResult(SOURCE, text, failed=True)
        elif outside.sends_words and not await policy_allows(
            session, host.run, DataLocation.EXTERNAL
        ):
            refusal = ToolResult(SOURCE, POLICY_REFUSED, failed=True)
        if refusal is not None:
            await _left(ctx)
            await _write(host, steps, run, step, call, args, refusal, 0)
            return refusal
        marked, own_before = reads.personal, set(reads.own_spaces)
        with caused_by(run.id):
            prepared = await outside.prepare(ctx, args)
            if isinstance(prepared, Prepared):
                held_back = (
                    reads.personal and outside.sends_words and prepared.through_space_account
                )
                sends = outside.begin is not None
                if grant == Grant.CONFIRM or held_back or sends:
                    held: ToolResult | Wait | Passed = Passed.ON_ITS_OWN
                    if held_back or not await on_its_own(ctx, spec, outside, prepared, agent):
                        held = await gate(
                            *(ctx, spec, args),
                            personal=reads.personal,
                            settles=not sends,
                            repeats=not sends,
                        )
                    if not isinstance(held, Passed):
                        prepared = held
                    elif sends:
                        prepared = await begun(ctx, outside, prepared, held)
        if isinstance(prepared, Wait):
            await steps.wait(run, prepared.until)
            return prepared
        if isinstance(prepared, ToolResult):  # refused, rejected or stale: not asked
            await _left(ctx)
            personal = reads.personal and not marked  # what it answered is hers (R18-3)
            own = reads.own_spaces - own_before
            await _write(
                host, steps, run, step, call, args, prepared, 0, personal=personal, own_spaces=own
            )
            return prepared
        if outside.begin is not None:  # sent from here on: never twice (external_step.py)
            placeholder = ToolResult(SOURCE, outside.unknown)
            await _write(host, steps, run, step, call, args, placeholder, 0, family=outside.family)
            return _Asking(prepared, placeholder)
        return _Asking(prepared)


async def _left(ctx: ToolContext) -> None:
    """A release of this call, approved and unsettled, that will not run: `stale`."""
    assert ctx.call is not None
    await settle_left(ctx.session, ctx.run, ctx.call, ApprovalOutcome.STALE)


async def _after(
    host: Host,
    step: int,
    call: ToolCall,
    args: BaseModel,
    spec: ToolSpec,
    outside: OutsideTool,
    prepared: Prepared,
    outcome: Any,
    duration_ms: int,
) -> ToolResult:
    async with host.unit() as session:
        statement = min(STEP_STATEMENT_TIMEOUT_SECONDS, max(host.seconds_left(), 0.1))
        steps, run, ctx, _ = await _context(host, session, step, call, statement)
        reads = host.run.reads
        pages, tickets, drafts = set(reads.pages), set(reads.tickets), set(reads.drafts)
        own_spaces, marked = set(reads.own_spaces), reads.personal
        was_outside, drive = reads.outside, drive_seen(reads)
        with caused_by(run.id):
            result = await outside.record(ctx, prepared, outcome)
        reads.drafts |= await ReadRepository(session, run.org_id).draft_spaces(reads.pages - pages)
        read = (reads.pages - pages, reads.tickets - tickets, reads.drafts - drafts)
        personal = reads.personal and not marked
        own = reads.own_spaces - own_spaces
        family = None if outside.begin is not None else outside.family  # its placeholder
        await _write(
            *(host, steps, run, step, call, args, result, duration_ms, read, personal, own),
            family=family,
            stranger=reads.outside and not was_outside,
            drive=drive_new(reads, drive),
        )
        return result


async def _write(
    host: Host,
    steps: RunSteps,
    run: Run,
    step: int,
    call: ToolCall,
    args: BaseModel,
    result: ToolResult,
    duration_ms: int,
    read: tuple[set[Any], set[Any], set[Any]] = (set(), set(), set()),
    personal: bool = False,
    own_spaces: set[Any] | None = None,
    *,
    family: str | None = None,
    stranger: bool = False,
    drive: Files | None = None,
) -> None:
    content = tool_content(
        step,
        call,
        args,
        result,
        duration_ms,
        read,
        personal=personal,
        own_spaces=own_spaces,
        outside=stranger,
        drive=drive,
    )
    if family is not None:
        content[OUTSIDE] = family
    await write_entry(host, steps, run, content)
