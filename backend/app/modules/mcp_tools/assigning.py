"""`assign_ticket` at `/mcp` (design 2026-12-25, decision 5): the catalog's tool with
the app's rules for a person: who may assign, and to whom. Assigning to an agent starts
its run on the ticket as in the app (`agents/triggers.on_assignment`); the answer names
that run, or says that none began. No handover rules: no run hands over here."""

import uuid

from app.core.principal import Principal, PrincipalType
from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_repository import RunRepository
from app.modules.agents.toolbox.base import NOT_FOUND
from app.modules.agents.toolbox.ticket_tool_args import AssignTicketArgs
from app.modules.agents.toolbox.ticket_tools import find_ticket, post_comment
from app.modules.agents.toolbox.writing import by, effect, refusal
from app.modules.mcp_tools.context import TokenContext
from app.modules.tickets.models import WorkItem, ticket_key
from app.modules.tickets.service import TicketService
from app.runtime.loop import ToolResult


async def assign_ticket(ctx: TokenContext, args: AssignTicketArgs) -> ToolResult:
    attrs = {"key": args.key}
    ticket = await find_ticket(ctx, args.key)
    if ticket is None:
        return refusal("ticket", NOT_FOUND, attrs)
    assignee = Principal(PrincipalType(args.assignee_type), args.assignee_id)

    async def write() -> ToolResult:
        runs = RunRepository(ctx.session, ctx.actor.org_id)
        before = set(await runs.open_on_ticket(assignee.id, ticket.id))
        await TicketService(ctx.session).update(
            ctx.actor, ticket.number, ticket.version, {"assignee": assignee}, by(ctx)
        )
        await post_comment(ctx, ticket, args.reason, "assign")
        text = f"Assigned {ticket_key(ticket.number)}."
        if assignee.type != PrincipalType.AGENT:
            return ToolResult("ticket", text, attrs)
        begun = set(await runs.open_on_ticket(assignee.id, ticket.id)) - before
        return ToolResult("ticket", f"{text} {await _said(ctx, ticket, begun)}", attrs)

    return await effect(ctx, "ticket", attrs, write)


async def _said(ctx: TokenContext, ticket: WorkItem, begun: set[uuid.UUID]) -> str:
    if begun:
        return f"The agent works on it, run id={begun.pop()}: get_agent_run tells how it goes."
    assert ticket.assignee_id is not None
    agent = await AgentRepository(ctx.session, ctx.actor.org_id).get(ticket.assignee_id)
    if agent is not None and agent.external:
        return "This agent works from outside and picks the ticket up itself."
    return "No run began: the ticket's thread says why, unless the agent had the ticket already."
