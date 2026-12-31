"""Asking AI members from the chat (Jan, 25 Dec 2026; `modules/assistant`): `list_agents`
and `ask_agent`. Both are offered to the assistant alone (`ToolSpec.explicit`, and no
other agent can be given them: `grants.py`), so no agent ever asks in a circle.

`ask_agent` puts the question into the person's own direct messages with the agent, in
her name and marked with the assistant's, and starts that agent's run as her message
there does: her rights, the agent's own tools, releases and budgets. The call then waits
(`run_ask`, `MAX_WAIT`); the run loop lets it go on once the agent is done
(`asks.settle_due`), and the call gives the answer. An agent that needs the person
herself (a question, a release), did not finish or takes too long is said in words, and
the chat goes on.

What the chat read must be allowed at the asked agent's model (`reads_allowed_at`), and
under the personal mark the person releases the question first (`writing.effect`); under
the outside mark too (`policy.watched`: a `WRITE` tool), and after the chat read something
not everybody may read (`leaks_into_organisation`). An agent that works on its own acts
on what it is asked without a card of its own, so asking it always waits for her release,
bound to that setting (`ask_subjects`); its card says so. What the chat had read is kept with
the question (`QuestionReads`), and every run that is given the question, the asked one
first, is judged by it (`told.py`): by the AI policy and the locks of then, by the leak
rule unless she released it. With
the answer the chat has read
what the agent read for it (`_take_over`): spaces, pages, tickets, drafts, files and the
marks, journaled with the call, so where the chat may write afterwards (the leak rule,
drafts) and what stops it (a page locked since) are as if it had read them itself. What
stood behind the agent's earlier answers counts for the AI policy alone, as in any run.

A question under way is past its release: `under_way` lets the call come back for the
answer without the gate (`ToolSpec.under_way`), which would call the release used."""

import uuid
from dataclasses import fields
from datetime import timedelta
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.authorship import VIA_TOKEN_CHARS, Authorship
from app.core.errors import NotFound
from app.core.models_base import utcnow
from app.modules.agents import outside_mark
from app.modules.agents.ask_models import QuestionReads, RunAsk
from app.modules.agents.ask_repository import AskRepository
from app.modules.agents.carried import judge
from app.modules.agents.models import Agent
from app.modules.agents.past_runs_repository import PastRunRepository
from app.modules.agents.read_policy import reads_allowed_at
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_models import Run, RunState, StopReason
from app.modules.agents.run_repository import RunRepository
from app.modules.agents.standing import refusal as standing_refusal
from app.modules.agents.standing import run_target, visible_agent
from app.modules.agents.step_records import reads_content
from app.modules.agents.told import behind
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext, Wait
from app.modules.agents.toolbox.shown import shown, within
from app.modules.agents.toolbox.writing import effect, leaks_into_organisation, refusal
from app.modules.ai.effective import personal_agents_allowed
from app.modules.ai.models import DataLocation
from app.modules.ai.repository import ConnectionRepository
from app.modules.messaging.dms import DmService
from app.modules.messaging.service import MessageService
from app.modules.messaging.visibility import ConversationReader
from app.runtime.loop import ToolResult

SOURCE = "agent"
ASKED = "asked_agent"  # the kind of its subject
MAX_AGENTS = 50
MAX_QUESTION = 8_000
MAX_WAIT = timedelta(minutes=15)
NONE = "There is no AI member to ask."
BUSY = (
    "The agent still works on something in the person's direct messages with it, or waits "
    "there for her answer. Nothing was sent."
)
POLICY = (
    "Not allowed: what you have read here may not go to that agent's language model (the "
    "AI policy of a space). Nothing was sent."
)
SLOW = (
    "The agent is still working. Its answer will stand in the person's direct messages "
    "with it: tell her so and go on without it."
)
NEEDS_HER = (
    "The agent needs the person herself: a question or a release waits in her direct "
    "messages with it. Tell her so and go on without it."
)
GONE = "The agent's answer is no longer there."
KEPT = "The agent answered, but its answer rests on something your language model may not get."


class ListAgentsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AskAgentArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_id: uuid.UUID
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION)
    ] = Field(description="In full: the agent knows nothing of this conversation")


async def list_agents(ctx: ToolContext, args: ListAgentsArgs) -> ToolResult:
    org_id = ctx.run.org_id
    personal = await personal_agents_allowed(ctx.session, org_id)
    repo = AgentRepository(ctx.session, org_id)
    agents = await repo.addressable(ctx.run.user_id, MAX_AGENTS + 1, personal=personal)
    lines: list[str] = []
    for agent in agents[:MAX_AGENTS]:
        line = f"- agent id={agent.id} name={shown(agent.name)} intro={shown(agent.intro)}"
        if not within(lines, line):
            break
        lines.append(line)
    if len(lines) < len(agents):
        lines.append("[more agents than shown here]")
    return ToolResult(SOURCE, "\n".join(lines) or NONE)


async def under_way(ctx: ToolContext) -> bool:
    """Whether this call asked already and only comes back for the answer."""
    if ctx.call is None:
        return False
    repo = AskRepository(ctx.session, ctx.run.org_id)
    return await repo.of_call(ctx.run.id, ctx.call.step, ctx.call.id) is not None


async def ask_subjects(ctx: ToolContext, args: AskAgentArgs) -> list[Subject] | None:
    """The agent, its version whether it works on its own: switched on since she was asked,
    the release is stale. No release is asked for one she may not ask."""
    try:
        agent = await visible_agent(ctx.session, ctx.actor, args.agent_id)
    except NotFound:
        return None
    return [Subject(ASKED, agent.id, int(agent.autonomous), None)]


async def ask_agent(ctx: ToolContext, args: AskAgentArgs) -> ToolResult | Wait:
    attrs = {"agent": str(args.agent_id)}
    if ctx.call is None:  # outside a run there is no call to come back to
        return refusal(SOURCE, NONE, attrs)
    repo = AskRepository(ctx.session, ctx.run.org_id)
    ask = await repo.of_call(ctx.run.id, ctx.call.step, ctx.call.id)
    if ask is None:
        return await _ask(ctx, repo, args, attrs)
    asked = await repo.run(ask.asked_run_id) if ask.asked_run_id is not None else None
    under_way = asked is not None and asked.state in (RunState.QUEUED, RunState.RUNNING)
    if under_way and ask.expires_at > utcnow():
        return Wait(ask.expires_at)
    await repo.close(ask)
    if asked is None:
        return refusal(SOURCE, GONE, attrs)
    if asked.state == RunState.WAITING:
        return ToolResult(SOURCE, NEEDS_HER, attrs)
    if under_way:
        return ToolResult(SOURCE, SLOW, attrs)
    return await _answered(ctx, repo, asked, attrs)


async def _ask(
    ctx: ToolContext, repo: AskRepository, args: AskAgentArgs, attrs: dict[str, str]
) -> ToolResult | Wait:
    assert ctx.call is not None
    call = ctx.call
    until = utcnow() + MAX_WAIT
    try:
        agent = await visible_agent(ctx.session, ctx.actor, args.agent_id)
    except NotFound:
        return refusal(SOURCE, NOT_FOUND, attrs)
    why = await standing_refusal(ctx.session, ctx.actor, agent)
    if why is not None:
        return refusal(SOURCE, f"The agent cannot work now ({why.value}).", attrs)
    if not await _may_go_to(ctx, agent):
        return refusal(SOURCE, POLICY, attrs)
    if agent.autonomous or await leaks_into_organisation(ctx):
        ctx.owed.release = True

    async def write() -> ToolResult:
        opened = await DmService(ctx.session).open(ctx.actor, [], agent.id)
        dm = await ConversationReader(ctx.session).readable(
            ctx.actor, opened.conversation.id, lock=True
        )
        if await RunRepository(ctx.session, ctx.run.org_id).open_in(dm.id):
            return refusal(SOURCE, BUSY, attrs)
        posted = await MessageService(ctx.session).post(
            ctx.actor, dm.id, args.question, by=await _in_her_name(ctx), asks=True
        )
        assert posted.agent_run is not None and posted.agent_run.run_id is not None  # judged above
        await repo.add(
            RunAsk(
                org_id=ctx.run.org_id,
                run_id=ctx.run.id,
                step=call.step,
                call_id=call.id,
                asked_run_id=posted.agent_run.run_id,
                agent_id=agent.id,
                expires_at=until,
                created_at=utcnow(),
            ),
            QuestionReads(
                org_id=ctx.run.org_id,
                message_id=posted.message.id,
                reads=reads_content(ctx.reads),
                released=ctx.released,
            ),
        )
        return ToolResult(SOURCE, "", attrs)

    result = await effect(ctx, SOURCE, attrs, write)
    return result if result.failed else Wait(until)


async def _in_her_name(ctx: ToolContext) -> Authorship:
    """The question is the person's (she asked the chat), shown as sent by the chat."""
    names = await AgentRepository(ctx.session, ctx.run.org_id).names({ctx.run.agent_id})
    name = names.get(ctx.run.agent_id, "")[:VIA_TOKEN_CHARS]
    return Authorship(ctx.actor.principal, via_token=name)


async def _may_go_to(ctx: ToolContext, agent: Agent) -> bool:
    """Whether what the chat read may reach the agent's model."""
    org_id = ctx.run.org_id
    target = await run_target(ctx.session, org_id, agent, ctx.run.user_id)
    if target is None:
        return False
    connection = await ConnectionRepository(ctx.session, org_id).get(target.connection_id)
    if connection is None:
        return False
    location = DataLocation(connection.data_location)
    return await reads_allowed_at(ctx.session, org_id, ctx.reads, location) is True


async def _answered(
    ctx: ToolContext, repo: AskRepository, asked: Run, attrs: dict[str, str]
) -> ToolResult:
    answer = await repo.answer(asked)
    if asked.stop_reason != StopReason.COMPLETED:
        return refusal(SOURCE, f"The agent did not finish ({asked.stop_reason}).", attrs)
    if answer is None:
        return refusal(SOURCE, GONE, attrs)
    judged = await judge(ctx.session, ctx.run.org_id, {asked.id}, ctx.location)
    if asked.id in judged.refused:
        return refusal(SOURCE, KEPT, attrs)
    spaces = await _take_over(ctx, asked)
    if spaces is None:
        return refusal(SOURCE, KEPT, attrs)
    ctx.reads.personal = ctx.reads.personal or answer.personal
    if judged.outside:
        outside_mark.note(ctx.reads)
    return ToolResult(SOURCE, answer.body_md, attrs, spaces=frozenset(spaces))


async def _take_over(ctx: ToolContext, asked: Run) -> set[uuid.UUID] | None:
    """What the asked run read is read by this one too; the spaces it read. None, and
    nothing noted, where the chat may not read one of them (any more)."""
    org_id = ctx.run.org_id
    journaled = ReadRepository(ctx.session, org_id)
    read = (await PastRunRepository(ctx.session, org_id).reads({asked.id}))[asked.id]
    now = await journaled.now(read)
    if now.blocked or (await behind(ctx.session, org_id, read.told)).blocked:
        return None  # locked for AI, trashed or gone since: it would end this run too
    spaces = read.spaces | now.spaces  # where a page moved to counts as well
    if spaces and await journaled.still_visible(ctx.actor, spaces) != spaces:
        return None
    for name in (field.name for field in fields(read)):
        setattr(ctx.reads, name, getattr(ctx.reads, name) | getattr(read, name))
    return read.spaces
