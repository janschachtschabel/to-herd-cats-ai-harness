"""The Drive tools of a run (plan M11 decision 21, task 17): `list_drive_links` here (in
the step's transaction, Google never asked), `search_drive` (`drive_search_tool.py`)
and `read_drive_file` (`drive_read_tool.py`), which ask Google outside the transaction
(`ToolSpec.outside`, `agents/outside_step.py`). All level 1, reading.

What exists for a run is `drive/agent_access.py`'s one rule: links the run's actor
reads whose space's AI policy admits the run's data location and that no lock reaches
(the link, its page, the same file anywhere). Anything else answers like an unknown id
(`NOT_FOUND`), the same words for a target that does not exist. Titles, names and text
come from Google: every result is framed `<untrusted source="drive">` by the loop.

What a tool read it notes (`note`): a link's space read by its rule in `Reads.spaces`
and the page or ticket it hangs on as reading that would (review M11 R17-1); what came
through the asking person's own connection marks the run (`Reads.personal`) and notes
her personal space and the link's space in `Reads.own_spaces` (a stricter policy there
later still counts), a draft it hangs on in `Reads.drafts`."""

import uuid
from collections.abc import Collection
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.config import get_settings
from app.modules.agents.own_things import person_of
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.ticket_tools import find_ticket
from app.modules.drive import agent_access
from app.modules.drive.agent_access import AgentDrive, AgentLink
from app.modules.drive.link_models import TargetKind
from app.runtime.loop import ToolResult

SOURCE = "drive"
FAMILY = "drive"
LINKS = 50
NOT_FOUND = "No Drive links found (or not readable)."
OWN = (
    "Read through the person's own Drive connection: for her alone. Anything you write "
    "anywhere else waits for her release of exactly that text."
)
NAME_CHARS = 200  # a name or title as shown to the model, quoted (review M11 R17-2)
MIME_CHARS = 100
TEXT_CHARS = 7_000  # a list's lines; with its notes within the loop's cut (8,000)
Key = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


def shown(value: str, most: int = NAME_CHARS) -> str:
    """`value` quoted as Python writes it, at most `most` characters (a name from
    Google has no bound of ours)."""
    quoted = repr(value)
    return quoted if len(quoted) <= most else quoted[: most - 2] + "…'"


def within(lines: list[str], line: str) -> bool:
    """Whether `line` still fits beside `lines` in what the loop shows of a result
    (`TEXT_CHARS`, room left for a note)."""
    return sum(len(x) + 1 for x in lines) + len(line) <= TEXT_CHARS


def mime_of(mime: str) -> str:
    return mime if len(mime) <= MIME_CHARS else mime[: MIME_CHARS - 1] + "…"


def reads_limit() -> int:
    return get_settings().drive_max_reads_per_run


class ListDriveLinksArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket: Key | None = None
    page_id: uuid.UUID | None = None
    space_id: uuid.UUID | None = None
    after: Annotated[uuid.UUID | None, Field(description="the last link id you were given")] = None

    @model_validator(mode="after")
    def _one(self) -> Self:
        if sum(v is not None for v in (self.ticket, self.page_id, self.space_id)) != 1:
            raise ValueError("name exactly one of ticket, page_id, space_id")
        return self


async def drive_of(ctx: ToolContext) -> AgentDrive:
    own = await person_of(ctx)
    return await agent_access.for_call(ctx.session, ctx.actor, ctx.location, own_person=own)


async def note(
    ctx: ToolContext,
    link: AgentLink,
    *,
    personal: bool,
    own_space: uuid.UUID | None,
    chain: Collection[str],
) -> None:
    """What reading `link`'s file (or a hit below it) notes (see the module). The link's
    target as reading it would (review M11 R17-1): a page as `read_page` notes it (the
    host notes a draft as a draft), a ticket as `read_ticket`. Through her own
    connection the space stays hers (`own_spaces`, plan decision 21), and a draft is
    noted as a draft all the same: what was linked on it stays among its editors.
    Either way the link and the file's `chain` are noted (`Reads.drive_links`,
    `drive_files`): a lock since blocks what the run read (review G2-1)."""
    ctx.reads.drive_links.add(link.id)
    ctx.reads.drive_files |= set(chain)
    if personal:
        ctx.reads.personal = True
        ctx.reads.own_spaces.add(link.space_id)
        if own_space is not None:
            ctx.reads.own_spaces.add(own_space)
        if link.target == TargetKind.PAGE:
            repo = ReadRepository(ctx.session, ctx.actor.org_id)
            ctx.reads.drafts |= await repo.draft_spaces({link.target_id})
        return
    ctx.reads.spaces.add(link.space_id)
    if link.target == TargetKind.PAGE:
        ctx.reads.pages.add(link.target_id)
    elif link.target == TargetKind.TICKET:
        ctx.reads.tickets.add(link.target_id)


async def list_drive_links(ctx: ToolContext, args: ListDriveLinksArgs) -> ToolResult:
    drive = await drive_of(ctx)
    if args.ticket is not None:
        ticket = await find_ticket(ctx, args.ticket)
        if ticket is None:
            return ToolResult(SOURCE, NOT_FOUND, failed=True)
        kind, target_id = TargetKind.TICKET, ticket.id
    elif args.page_id is not None:
        kind, target_id = TargetKind.PAGE, args.page_id
    else:
        assert args.space_id is not None
        kind, target_id = TargetKind.SPACE, args.space_id
    links = await drive.links(kind, target_id, LINKS + 1, after=args.after)
    if not links:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    lines: list[str] = []
    for n, link in enumerate(links[:LINKS]):
        line = (
            f"- link id={link.id} {'folder' if link.is_folder else 'file'} "
            f"title={shown(link.title)} type={mime_of(link.mime)}"
        )
        if not within(lines, line):  # the rest on the next page, never cut off
            lines.append(f"(more: call again with after={links[n - 1].id})")
            break
        lines.append(line)
    else:
        if len(links) > LINKS:
            lines.append(f"(more: call again with after={links[LINKS - 1].id})")
    first = links[0]
    ctx.reads.spaces.add(first.space_id)
    if kind == TargetKind.PAGE:
        ctx.reads.pages.add(target_id)
    elif kind == TargetKind.TICKET:
        ctx.reads.tickets.add(target_id)
    return ToolResult(SOURCE, "\n".join(lines), spaces=frozenset({first.space_id}))


async def outside_only(ctx: ToolContext, args: object) -> ToolResult:
    """The runner of a tool the host calls through `outside_step.py` only."""
    raise RuntimeError("an outside tool runs through its host's two transactions")
