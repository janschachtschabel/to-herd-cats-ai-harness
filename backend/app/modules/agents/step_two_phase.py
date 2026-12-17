"""What a tool's step in two transactions around a call outside the system shares
(`external_step.py`: an external MCP server's tool, plan M8 decision 8;
`outside_step.py`: a tool that asks a provider, plan M11 decision 23): the host it
runs for, and how it writes a call's journal entry.

Each entry is a `run_event` of the call (its step and call id); the journal keeps the
later one where a call has two (`journal.py`), so a step that writes a placeholder
before it sends (external tools) and its real result after writes both through here.
`OUTSIDE` marks the entry of a call that asked its provider with the tool's family
(the per-run cap counts them, `outside_step.asked`)."""

from typing import Any, Protocol

from app.modules.agents.approvals.gate import settle_timed_out
from app.modules.agents.executor_repository import RunSteps
from app.modules.agents.run_models import EventKind, Run
from app.modules.agents.step_checks import owned
from app.modules.agents.step_records import TIMED_OUT_SOURCE, TOOL_TIMED_OUT, tool_content
from app.modules.agents.toolbox.base import CallRef, RunRef
from app.modules.agents.working import Unit, Working
from app.runtime.loop import ToolCall, ToolResult

OUTSIDE = "outside"  # an entry's key: the family of a call that asked its provider


class Host(Protocol):
    """What of the run's host (`step_host.RunHost`) a call needs."""

    unit: Unit
    run: Working

    def seconds_left(self) -> float: ...
    def ref(self) -> RunRef: ...
    def next_seq(self) -> int: ...


async def write_entry(host: Host, steps: RunSteps, run: Run, content: dict[str, object]) -> None:
    """The call's entry, as the next of the run's journal; the run's lease runs on."""
    await steps.event(host.next_seq(), EventKind.TOOL_CALL, content)
    steps.keep(run)


async def write_timed_out(
    host: Host, step: int, call: ToolCall, args: Any, family: str
) -> ToolResult:
    """A reading call whose record timed out after its provider answered: the timeout
    as its result (a release `failed`, as `step_host` writes it), marked with its
    `family`, so the per-run cap counts the call that was made (review G2-3)."""
    result = ToolResult(TIMED_OUT_SOURCE, TOOL_TIMED_OUT)
    async with host.unit() as session:
        steps, run, _ = await owned(session, host.run)
        await settle_timed_out(session, host.ref(), CallRef(step, call.id))
        content = tool_content(step, call, args, result, 0)
        content[OUTSIDE] = family
        await write_entry(host, steps, run, content)
    return result
