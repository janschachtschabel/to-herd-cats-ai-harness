"""Where a file an agent makes goes (spec `2027-01-01-word-und-excel-dateien-design.md`).

- On the page named (`page_id`): one the run reads and may edit, never an agent's memory
  nor a page locked for AI; in a space several work in only where agents write directly
  (`agent_write_policy`), as for the page's text.
- Else on the page for loose files (`wiki/space_files.py`) of `space_id`; without one of
  the space the run answers in, or, alone with the person, of her own. That page is there
  to take files, so a space that wants proposals for its pages takes them too.

What the run read must be for those who read the target (`writing.leaks_into`). Her own
space, asked for where she is alone with the agent and read by nobody else, shows nobody
anything new; the personal mark asks her there as everywhere. The AI chat asks her before
it puts a file anywhere else, as it would for a page (its entry for `create_page`).

A file whose target lets an AI read it that may not have all the run read is locked for AI
(`no_ai`): people read it, and no AI carries the content on."""

import uuid
from dataclasses import dataclass

from app.core.access import Action, can
from app.modules.agents.memory import is_memory
from app.modules.agents.read_policy import reads_allowed_at
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.repository import AgentRepository
from app.modules.agents.scope import PlaceKind, place_of
from app.modules.agents.scope_repository import ScopeRepository
from app.modules.agents.toolbox.base import NOT_FOUND, Grant, Subject, ToolContext
from app.modules.agents.toolbox.file_args import FileArgs
from app.modules.agents.toolbox.wiki_tools import USE_UPDATE_MEMORY, readable_page
from app.modules.agents.toolbox.writing import (
    closed_to_ai,
    is_assistant,
    leaks_into,
    release_first,
)
from app.modules.ai.models import DataLocation
from app.modules.ai.policy import connection_allowed
from app.modules.proposals.service import ProposalService
from app.modules.spaces.repository import SpaceRepository
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.space_files_repository import SpaceFilesRepository

NO_PLACE = (
    "Say where the file goes: name a space_id you may write in (the person's own space is "
    "not open to you) or a page_id."
)
LOOSE_ONLY = (
    "This space takes changes to its pages from agents only as proposals. Leave page_id out "
    "and name its space_id: the file then goes to the space's page for files."
)


@dataclass(frozen=True, slots=True)
class Target:
    space_id: uuid.UUID
    page: Page | None  # None: the space's page for loose files
    no_ai: bool


async def find(ctx: ToolContext, args: FileArgs) -> Target | str:
    """Where the file goes, or why it is not made."""
    own = await SpaceRepository(ctx.session).get_personal(ctx.run.org_id, ctx.run.user_id)
    own_id = own.id if own is not None else None
    found = await _page(ctx, args, own_id) if args.page_id else await _space(ctx, args, own_id)
    if isinstance(found, str):
        return found
    space_id, page = found
    if await _hers_alone(ctx, space_id, own_id):
        release_first(ctx)
    else:
        draft = page is not None and page.status == PageStatus.DRAFT
        if why := await leaks_into(ctx, space_id, editors_only=draft):
            return why
    if space_id != own_id and await _chat_asks(ctx):
        ctx.owed.release = True
    return Target(space_id, page, await _locked(ctx, space_id))


async def subjects(ctx: ToolContext, args: FileArgs) -> list[Subject] | None:
    """What a release is bound to: the page or space, whatever its text is by then. None
    for a call refused anyway."""
    found = await find(ctx, args)
    if isinstance(found, str):
        return None
    if found.page is not None:
        return [Subject("page", found.page.id, 0, found.space_id)]
    return [Subject("space", found.space_id, 0, found.space_id)]


async def _page(
    ctx: ToolContext, args: FileArgs, own_id: uuid.UUID | None
) -> tuple[uuid.UUID, Page] | str:
    assert args.page_id is not None
    page = await readable_page(ctx, args.page_id)
    if page is None or (args.space_id is not None and args.space_id != page.space_id):
        return NOT_FOUND
    if not await can(ctx.session, ctx.actor, Action.PAGE_EDIT, page.space_id):
        return NOT_FOUND
    if await is_memory(ctx.session, page):
        return USE_UPDATE_MEMORY
    direct = ProposalService(ctx.session).agent_writes_directly
    if page.space_id != own_id and not await direct(ctx.actor, page.space_id):
        return LOOSE_ONLY
    return page.space_id, page


async def _space(
    ctx: ToolContext, args: FileArgs, own_id: uuid.UUID | None
) -> tuple[uuid.UUID, None] | str:
    space_id = args.space_id or await _default(ctx, own_id)
    if space_id is None:
        return NO_PLACE
    allowed = await can(ctx.session, ctx.actor, Action.PAGE_CREATE, space_id)
    if not allowed or await closed_to_ai(ctx, space_id):
        return NOT_FOUND if args.space_id else NO_PLACE
    loose = await SpaceFilesRepository(ctx.session).live_page(ctx.run.org_id, space_id)
    return NOT_FOUND if loose is not None and loose.no_ai else (space_id, None)


async def _default(ctx: ToolContext, own_id: uuid.UUID | None) -> uuid.UUID | None:
    run = ctx.run
    place = await place_of(ctx.session, run.org_id, run.conversation_id, run.user_id)
    if place is None or place.kind == PlaceKind.DM:
        return None
    return place.space_id if place.kind == PlaceKind.SPACE else own_id


async def _hers_alone(ctx: ToolContext, space_id: uuid.UUID, own_id: uuid.UUID | None) -> bool:
    if space_id != own_id or await ctx.alone_with() is None:
        return False
    repo = ScopeRepository(ctx.session, ctx.run.org_id)
    return not await repo.read_by_others(space_id, ctx.run.user_id)


async def _chat_asks(ctx: ToolContext) -> bool:
    """Whether the run is the AI chat's and a page elsewhere would ask her first."""
    if not await is_assistant(ctx):
        return False
    entries = await AgentRepository(ctx.session, ctx.run.org_id).tool_entries(ctx.run.agent_id)
    return entries.get("create_page", Grant.ALLOW) != Grant.ALLOW


async def _locked(ctx: ToolContext, space_id: uuid.UUID) -> bool:
    policies = await ReadRepository(ctx.session, ctx.run.org_id).policies({space_id})
    for location in DataLocation:
        readable = all(connection_allowed(location, policy) for policy in policies)
        if readable and not await reads_allowed_at(
            ctx.session, ctx.run.org_id, ctx.reads, location
        ):
            return True
    return False
