"""`create_page` (level 3; design `2026-12-30-agenten-selbststaendig-design.md`, S4): a
new wiki page written and published at once, by the rules of `update_page`
(`wiki_tools.py`): only where the space takes direct writes from agents
(`agent_write_policy = direct`, elsewhere the hint to propose), with `page.create` there
for the run, never in a space or under a page closed to AI, and only what the space's
readers may read (`writing.leaks_into`). Below a draft it stays a draft, as a person's
page does (then only what the space's editors may read). Its first version carries the
agent and the run; the page is announced like any published one."""

import uuid

from pydantic import BaseModel, ConfigDict

from app.core.access import Action, can
from app.core.principal import PrincipalType
from app.modules.agents.memory import is_memory
from app.modules.agents.toolbox.base import NOT_FOUND, Subject, ToolContext, WriteContext
from app.modules.agents.toolbox.wiki_tools import (
    USE_UPDATE_MEMORY,
    Content,
    PageTitle,
    page_subject,
    readable_page,
)
from app.modules.agents.toolbox.writing import by, closed_to_ai, effect, leaks_into, refusal
from app.modules.proposals.service import ProposalService
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.service import PageService
from app.modules.wiki_care.guard import makes_by_proposal
from app.runtime.loop import ToolResult

PROPOSE_INSTEAD = "This space takes pages from agents only as proposals: use propose_new_page."
NOT_AMONG_SOURCES = (
    "You keep this wiki: below its sources, and as its page of rules, you make no page. "
    "Put it elsewhere, or use propose_new_page."
)


class CreatePageArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID
    parent_id: uuid.UUID | None = None
    title: PageTitle
    content_md: Content


async def _checked(
    ctx: WriteContext, args: CreatePageArgs
) -> tuple[Page | None, bool] | ToolResult:
    """The parent page and whether the new one stays a draft, or why nothing is made."""
    attrs = {"space": str(args.space_id)}
    if not await can(ctx.session, ctx.actor, Action.PAGE_CREATE, args.space_id) or (
        await closed_to_ai(ctx, args.space_id)
    ):
        return refusal("wiki", NOT_FOUND, attrs)
    if not await ProposalService(ctx.session).agent_writes_directly(ctx.actor, args.space_id):
        return refusal("wiki", PROPOSE_INSTEAD, attrs)
    parent, draft = None, False
    if args.parent_id is not None:
        parent = await readable_page(ctx, args.parent_id)
        if parent is None or parent.space_id != args.space_id:
            return refusal("wiki", NOT_FOUND, attrs)
        if await is_memory(ctx.session, parent):  # its rules: `memory_tools`
            return refusal("wiki", USE_UPDATE_MEMORY, attrs)
        draft = parent.status == PageStatus.DRAFT  # only the space's editors read it
    writer = by(ctx).principal
    if writer.type == PrincipalType.AGENT and await makes_by_proposal(
        ctx.session, ctx.actor.org_id, writer.id, parent, args.title
    ):
        return refusal("wiki", NOT_AMONG_SOURCES, attrs)
    if why := await leaks_into(ctx, args.space_id, editors_only=draft):
        return refusal("wiki", why, attrs)
    return parent, draft


async def create_page(ctx: WriteContext, args: CreatePageArgs) -> ToolResult:
    found = await _checked(ctx, args)
    if isinstance(found, ToolResult):
        return found
    draft = found[1]
    attrs = {"space": str(args.space_id)}

    async def write() -> ToolResult:
        page = await PageService(ctx.session).create(
            ctx.actor,
            args.space_id,
            args.parent_id,
            args.title,
            args.content_md,
            source=ctx.source,
            publish=not draft,
            by=by(ctx),
        )
        published = page.status == PageStatus.PUBLISHED
        state = "published" if published else "a draft, as its parent page is"
        text = f"Page id={page.id} created ({state}, version {page.version})."
        return ToolResult("wiki", text, {**attrs, "page": str(page.id)})

    return await effect(ctx, "wiki", attrs, write)


async def create_subjects(ctx: ToolContext, args: CreatePageArgs) -> list[Subject] | None:
    """No release is asked for a call that is refused anyway."""
    found = await _checked(ctx, args)
    if isinstance(found, ToolResult):
        return None
    space = Subject("space", args.space_id, 0, args.space_id)
    return [space] if found[0] is None else [space, page_subject(found[0])]
