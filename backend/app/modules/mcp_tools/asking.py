"""Commissioning AI members at `/mcp` (design 2026-12-25), offered to a personal
`write` token while the administration's switch is on (`exposed.tools_for`).

- `list_agents` (reading): the agents the person may give work in the app too: the
  organisation's and her own, by name.
- `ask_agent`: her words go into her direct messages with the agent, marked with the
  token's name, and start its run as her message there does: her rights, the agent's
  tools, its releases and budgets, the answer in the app. Nothing is sent when the agent
  cannot run now or still has a run there: the DM's row is locked before the look, so
  two calls (or a call and her own message in the app) never both begin one.

The answer is read with `get_agent_run` (`agent_runs.py`).
"""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.access import Action, can
from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_repository import RunRepository
from app.modules.agents.standing import refusal as standing_refusal
from app.modules.agents.standing import visible_agent
from app.modules.agents.toolbox.base import NOT_FOUND, Effect, ToolSpec, WriteContext
from app.modules.agents.toolbox.shown import shown, within
from app.modules.agents.toolbox.writing import by, effect, refusal
from app.modules.ai.effective import personal_agents_allowed
from app.modules.mcp_tools.context import TokenContext
from app.modules.messaging.dms import DmService
from app.modules.messaging.service import MessageService
from app.modules.messaging.visibility import ConversationReader
from app.runtime.loop import ToolResult

SOURCE = "agent"
MAX_AGENTS = 50
MAX_TASK_CHARS = 8_000
BUSY = (
    "The agent still works on something in your direct messages, or waits there for your "
    "answer. Nothing was sent. Ask again once it is done"
)
Task = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TASK_CHARS)
]


class ListAgentsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AskAgentArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_id: uuid.UUID
    task: Task = Field(
        description="What the agent shall do, in full: it knows nothing of your own context"
    )


async def list_agents(ctx: TokenContext, args: ListAgentsArgs) -> ToolResult:
    if not await can(ctx.session, ctx.actor, Action.AI_USE):
        return refusal(SOURCE, NOT_FOUND)
    org_id, me = ctx.actor.org_id, ctx.actor.principal.id
    personal = await personal_agents_allowed(ctx.session, org_id)
    repo = AgentRepository(ctx.session, org_id)
    agents = await repo.addressable(me, MAX_AGENTS + 1, personal=personal)
    lines: list[str] = []
    for agent in agents[:MAX_AGENTS]:
        whose = " (yours alone)" if agent.owner_user_id is not None else ""
        line = f"- agent id={agent.id} name={shown(agent.name)}{whose} intro={shown(agent.intro)}"
        if not within(lines, line):
            break
        lines.append(line)
    if len(lines) < len(agents):
        lines.append("[more agents than shown here]")
    return ToolResult(SOURCE, "\n".join(lines) or NOT_FOUND)


async def ask_agent(ctx: TokenContext, args: AskAgentArgs) -> ToolResult:
    attrs = {"agent": str(args.agent_id)}

    async def write() -> ToolResult:
        agent = await visible_agent(ctx.session, ctx.actor, args.agent_id)
        why = await standing_refusal(ctx.session, ctx.actor, agent)
        if why is not None:
            return refusal(SOURCE, f"The agent cannot work now ({why.value}).", attrs)
        opened = await DmService(ctx.session).open(ctx.actor, [], agent.id)
        conversations = ConversationReader(ctx.session)
        dm = await conversations.readable(ctx.actor, opened.conversation.id, lock=True)
        if await RunRepository(ctx.session, ctx.actor.org_id).open_in(dm.id):
            return refusal(SOURCE, f"{BUSY}.", attrs)
        posted = await MessageService(ctx.session).post(
            ctx.actor, dm.id, args.task, by=by(ctx), asks=True
        )
        assert posted.agent_run is not None and posted.agent_run.run_id is not None  # judged above
        run_id = posted.agent_run.run_id
        said = f"{shown(agent.name)} has the task, run id={run_id}. Its answer: get_agent_run."
        return ToolResult(SOURCE, said, {**attrs, "run": str(run_id)})

    return await effect(ctx, SOURCE, attrs, write)


async def never(ctx: WriteContext, args: BaseModel) -> ToolResult:  # pragma: no cover
    raise AssertionError("tools for commissioning run through `exposed.py`, never a run")


LIST_AGENTS = ToolSpec(
    name="list_agents",
    description=(
        "List the AI members you may give work (ask_agent, assign_ticket), with id, name "
        "and introduction."
    ),
    args=ListAgentsArgs,
    run=never,
    level=1,
    effect=Effect.READ,
)
ASK_AGENT = ToolSpec(
    name="ask_agent",
    description=(
        "Give an AI member (id from list_agents) a task. It works on it in the background "
        "with your rights; the task and the answer also stand in your direct messages "
        "with it. Returns a run id: read the state and the answer with get_agent_run, "
        "asking again after a while. One task at a time per agent."
    ),
    args=AskAgentArgs,
    run=never,
    level=3,
    effect=Effect.WRITE,
)
