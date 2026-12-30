"""The first reading tools (plan M5 decision 4): `search`, `read_page`, `read_ticket`,
through the services with the run's actor (`agents/actor.py`), so the same rights
apply as for the person, narrowed to what the agent may read.

`search` finds by words and by meaning (plan M5 rest, task 12): the query's vector is
made before the call's transaction opens (`query_vector`, `ToolSpec.ahead`), in the
worker for a run, in the API process for `/mcp`.

What AI may not read is left out in the statement that applies the rights (spec 7.3,
`ai/policy_filters.py`): `search` finds only pages, tickets and converted files (plan
M5 rest, task 5) in spaces whose policy lets the run's connection receive them, and no
page or file locked for AI, so nothing else shows up even as a title or a snippet; a
file hit names its id for `read_attachment` and is noted like its page. Names are
quoted and cut, and the hits stop within what the loop shows of a result, saying how
many were left out; only the hits shown are noted (review M5 RA5-5).
`read_page` (in parts when it is long, and with the files on it that AI may read) and
`read_ticket` refuse spaces with policy `none` and pages locked for
AI; content of a `restricted` space they do return, and the run stops with
`policy_blocked` before its next model call if its connection may not receive it (the
check in `step_host.py`). Whatever a tool could not find or may not read answers the
same "not found".
"""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.access import Action, space_ids_with
from app.core.errors import NotFound
from app.core.principal import PrincipalType
from app.modules.agents import outside_mark
from app.modules.agents.toolbox.base import NOT_FOUND, CallContext, Units
from app.modules.agents.toolbox.shown import shown, within
from app.modules.agents.toolbox.skill_tools import PART_CHARS, most_parts, split
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.search import near
from app.modules.search.fusion import HitType
from app.modules.search.service import AiHit, SearchHit, SearchService
from app.modules.spaces.models import Space
from app.modules.tickets.base import readable, view_of
from app.modules.tickets.models import WorkItem, ticket_key
from app.modules.tickets.repository import TicketRepository, TicketScope
from app.modules.tickets.search import TicketHit, key_number
from app.modules.wiki.file_reading_repository import FileReadingRepository
from app.modules.wiki.file_search import FileHit
from app.modules.wiki.models import MAX_CONTENT_CHARS, Page
from app.modules.wiki.visibility import PageReader
from app.runtime.loop import ToolResult

SEARCH_HITS = 8
PAGE_FILES = 50  # named with a page; its newest
MAX_PAGE_PARTS = most_parts(MAX_CONTENT_CHARS)


class SearchArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ReadPageArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page_id: uuid.UUID
    part: Annotated[int, Field(ge=1, le=MAX_PAGE_PARTS)] = 1


class ReadTicketArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


async def query_vector(
    units: Units, org_id: uuid.UUID, asker: uuid.UUID, args: SearchArgs
) -> near.Near | None:
    """The search's `ahead`: the query's vector, or None for the full text alone."""
    return await near.prepare(units, org_id, args.query, asker=asker)


# Hits of a kind are found only by whoever may open them (pages: the search itself).
_READ_BY: dict[HitType, str] = {"ticket": "read_ticket", "file": "read_attachment"}


async def search(ctx: CallContext, args: SearchArgs) -> ToolResult:
    vector = ctx.ahead if isinstance(ctx.ahead, near.Near) else None
    without = {kind for kind, tool in _READ_BY.items() if not ctx.offers(tool)}
    hits = await SearchService(ctx.session).for_ai(
        ctx.actor,
        args.query,
        location=ctx.location,
        limit=SEARCH_HITS,
        near=vector,
        without=without,
    )
    lines: list[str] = []
    shown_hits: list[AiHit] = []
    for hit in hits:
        line = _line(hit)
        if not within(lines, line):  # what the loop shows of a result (review M5 RA5-5)
            break
        lines.append(line)
        shown_hits.append(hit)
    for hit in shown_hits:
        ctx.reads.spaces.add(hit.space_id)
        if isinstance(hit, SearchHit):
            ctx.reads.pages.add(hit.id)
        elif isinstance(hit, FileHit):
            ctx.reads.pages.add(hit.page_id)
            ctx.reads.attachments.add(hit.id)
        else:
            ctx.reads.tickets.add(hit.id)
    if len(shown_hits) < len(hits):
        lines.append(f"[{len(hits) - len(shown_hits)} more hits not shown: search narrower]")
    tickets = [hit.id for hit in shown_hits if isinstance(hit, TicketHit)]
    await outside_mark.mark_tickets(ctx.session, ctx.actor.org_id, ctx.reads, tickets)
    found = frozenset(hit.space_id for hit in shown_hits)
    return ToolResult("search", "\n".join(lines) or NOT_FOUND, {"query": args.query}, found)


def _line(hit: AiHit) -> str:
    """One hit; names and titles quoted and cut (`toolbox/shown.py`, review M5 RA5-5)."""
    if isinstance(hit, SearchHit):
        return (
            f"- page id={hit.id} title={shown(hit.title)} space={shown(hit.space_name)}\n"
            f"  {hit.snippet}"
        )
    if isinstance(hit, FileHit):
        return (
            f"- file id={hit.id} name={shown(hit.filename)} page={shown(hit.page_title)} "
            f"page_id={hit.page_id} space={shown(hit.space_name)}\n  {hit.snippet}"
        )
    return (
        f"- ticket key={ticket_key(hit.number)} title={shown(hit.title)} "
        f"kind={hit.kind} status={shown(hit.status.name)} space={shown(hit.space_name)}\n"
        f"  {hit.snippet}"
    )


async def read_page(ctx: CallContext, args: ReadPageArgs) -> ToolResult:
    try:
        page = await PageReader(ctx.session).for_ai(ctx.actor, args.page_id)
    except NotFound:
        return ToolResult("wiki", NOT_FOUND, {"id": str(args.page_id)})
    ctx.reads.spaces.add(page.space_id)
    ctx.reads.pages.add(page.id)
    attrs, spaces = {"id": str(page.id)}, frozenset({page.space_id})
    files = await _files(ctx, page)
    if len(page.content_md) + len(files) <= PART_CHARS:
        return ToolResult("wiki", f"# {page.title}\n\n{page.content_md}{files}", attrs, spaces)
    parts = split(page.content_md)
    if len(files) + len(parts[-1]) > PART_CHARS:
        parts.append("")  # the files on their own
    if args.part > len(parts):
        return ToolResult("wiki", f"The page has {len(parts)} parts.", attrs, spaces)
    head = f"# {page.title}\n\n(Part {args.part} of {len(parts)}"
    if args.part < len(parts):
        head += f": call read_page with part={args.part + 1} for the rest"
    text = f"{head}.)\n\n{parts[args.part - 1]}{files if args.part == len(parts) else ''}"
    return ToolResult("wiki", text, attrs, spaces)


async def _files(ctx: CallContext, page: Page) -> str:
    """The files on the page AI may read, as lines below its text."""
    if not ctx.offers("read_attachment"):
        return ""
    found = await FileReadingRepository(ctx.session, ctx.actor.org_id).of_page(page.id, PAGE_FILES)
    if not found:
        return ""
    lines = ["", "", "Files on this page (read_attachment):"]
    for file_id, name, state in found:
        ctx.reads.attachments.add(file_id)
        line = f"- file id={file_id} name={shown(name)}"
        lines.append(line if state == "done" else f"{line} (not converted: {state or 'none'})")
    return "\n".join(lines)


async def read_ticket(ctx: CallContext, args: ReadTicketArgs) -> ToolResult:
    number = key_number(args.key)
    if number is None:
        return ToolResult("ticket", NOT_FOUND, {"key": args.key})
    repo = TicketRepository(ctx.session, ticket_scope(ctx))
    try:
        ticket = await readable(ctx.session, ctx.actor, repo, number)
        view = await view_of(ctx.session, ctx.actor, repo, ticket.id)
    except NotFound:
        return ToolResult("ticket", NOT_FOUND, {"key": args.key})
    ctx.reads.spaces.add(ticket.space_id)
    ctx.reads.tickets.add(ticket.id)
    named = {ticket.id} | ({ticket.parent_id} if ticket.parent_id else set())
    outside = await outside_mark.mark_tickets(ctx.session, ctx.actor.org_id, ctx.reads, named)
    fields = [
        f"key: {ticket_key(ticket.number)}",
        *([f"origin: {outside_mark.FROM_OUTSIDE}"] if ticket.id in outside else []),
        f"title: {ticket.title}",
        f"kind: {ticket.kind}",
        f"status: {view.status.name} ({view.status.category})",
        f"priority: {ticket.priority}",
        f"assignee: {view.assignee_name or '-'}",
        f"reporter: {_reporter(ticket, view.reporter_name)}",
        f"due: {ticket.due_on.isoformat() if ticket.due_on else '-'}",
        f"parent: {ticket_key(view.parent.number) if view.parent else '-'}",
        f"tags: {', '.join(tag.name for tag in view.tags) or '-'}",
    ]
    text = "\n".join(fields) + "\n\n" + ticket.description_md
    attrs = {"key": ticket_key(ticket.number)}
    return ToolResult("ticket", text, attrs, frozenset({ticket.space_id}))


def _reporter(ticket: WorkItem, name: str | None) -> str:
    """The reporter's name; `system` for a ticket made from outside (plan M11 task
    15a: the mail intake), `-` for someone the organisation no longer knows."""
    if ticket.reporter_type == PrincipalType.SYSTEM:
        return "system"
    return name or "-"


def ticket_scope(ctx: CallContext, *, located: bool = False) -> TicketScope:
    """The spaces where the run may read tickets, without those AI may not read; if
    `located`, also without those the run's connection may not receive."""
    location = ctx.location if located else None
    spaces = space_ids_with(ctx.actor, Action.TICKET_READ).where(
        Space.id.in_(ai_space_ids(ctx.actor.org_id, location))
    )
    return TicketScope(ctx.actor.org_id, spaces)
