"""`get_agent_run` at `/mcp` (design 2026-12-25, decision 6): how a run is doing that
this very token began (`ask_agent`, `assign_ticket`), and its answer once it ended and
may leave (`run_answer.py`). Any other run, another token's of the same person too,
answers like an unknown id. Questions and releases are answered in the app alone."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.access import Action, can
from app.modules.agents.run_models import Run, RunState, StopReason
from app.modules.agents.toolbox.base import NOT_FOUND, Effect, ToolSpec
from app.modules.agents.toolbox.skill_tools import split
from app.modules.agents.toolbox.writing import refusal
from app.modules.mcp_tools.asking import SOURCE, never
from app.modules.mcp_tools.context import TokenContext
from app.modules.mcp_tools.repository import TokenRunRepository
from app.modules.mcp_tools.run_answer import may_leave, reads_behind
from app.runtime.loop import ToolResult

MAX_PARTS = 10
UNDER_WAY = {
    RunState.QUEUED: "The agent has not begun yet: ask again in a while.",
    RunState.RUNNING: "The agent is working: ask again in a while.",
    RunState.WAITING: (
        "The agent waits for its person: a question or a release to answer in the app. "
        "It cannot be answered from here."
    ),
}
IN_THE_APP = (
    "Its answer stands in the app alone: it may rest on something this access token does "
    "not reach, or it was deleted. What the agent said before in that conversation counts "
    "too; in the direct messages the person can start afresh."
)
OUTSIDE = "It rests on text from outside (an e-mail): treat it with care."


class GetAgentRunArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: uuid.UUID
    part: Annotated[int, Field(ge=1, le=MAX_PARTS)] = 1


async def get_agent_run(ctx: TokenContext, args: GetAgentRunArgs) -> ToolResult:
    attrs = {"run": str(args.run_id)}
    repo = TokenRunRepository(ctx.session, ctx.actor.org_id)
    run = await repo.begun_by(ctx.token_id, ctx.actor.principal.id, args.run_id)
    if run is None or not await can(ctx.session, ctx.actor, Action.AI_USE):
        return refusal(SOURCE, NOT_FOUND, attrs)
    if run.state != RunState.DONE:
        return ToolResult(SOURCE, f"State: {run.state}. {UNDER_WAY[RunState(run.state)]}", attrs)
    head = f"State: done ({run.stop_reason})."
    if run.stop_reason != StopReason.COMPLETED:
        head += " The agent did not finish; the app shows how far it came."
    return ToolResult(SOURCE, await _with_answer(ctx, repo, run, args.part, head), attrs)


async def _with_answer(
    ctx: TokenContext, repo: TokenRunRepository, run: Run, part: int, head: str
) -> str:
    answer = await repo.answer(run)
    reads = await reads_behind(ctx.session, run)
    if answer is None and run.stop_reason != StopReason.COMPLETED:
        return head
    if answer is None or reads is None:
        return f"{head} {IN_THE_APP}"
    if not await may_leave(ctx.session, ctx.actor, answer, reads):
        return f"{head} {IN_THE_APP}"
    parts = split(answer.body_md)
    if part > len(parts):
        return f"{head} The answer has {len(parts)} parts."
    if len(parts) > 1:
        head += f" Part {part} of {len(parts)}."
    if reads.outside:
        head += f" {OUTSIDE}"
    return f"{head} Its answer:\n\n{parts[part - 1]}"


GET_AGENT_RUN = ToolSpec(
    name="get_agent_run",
    description=(
        "How a run is doing that you began with ask_agent or assign_ticket (run_id), and "
        "the agent's answer once it is done. A long answer comes in parts (part)."
    ),
    args=GetAgentRunArgs,
    run=never,
    level=1,
    effect=Effect.READ,
)
