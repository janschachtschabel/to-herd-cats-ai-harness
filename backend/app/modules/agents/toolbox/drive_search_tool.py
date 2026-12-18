"""`search_drive(query)` (plan M11 decisions 9, 21, 22; task 17): Google's full-text
search below the linked folders a run may know of (`drive_tools.py`), one page per
request, through the connection `agent_access.via` names for each link. It sends words
the model wrote (`sends_words`): `outside_step.py` asks the policy for `external`
first, and under the personal mark a search through a space's connection waits for
the person's release of exactly the query. Single linked files are not searched (Drive
cannot narrow a search to ids). A hit counts only while its link still exists for the
run when the answer is written, and never when its live chain up to the linked folder
is locked anywhere (I8, review M11 R17-3: `drive/locks.py`, as `read_drive_file`); a
hit whose chain cannot be judged within the budget is left out (`truncated`)."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.modules.agents.toolbox.base import Prepared, ToolContext
from app.modules.agents.toolbox.drive_tools import (
    OWN,
    SOURCE,
    drive_of,
    mime_of,
    note,
)
from app.modules.agents.toolbox.shown import shown, within
from app.modules.drive import agent_reading, ids, locks
from app.modules.drive.agent_access import MAX_LINKS, Via
from app.modules.drive.agent_reading import Searched
from app.modules.drive.details import tell_refused
from app.modules.drive.search_plan import Plan, lay_out
from app.runtime.loop import ToolResult

HITS = 20
NOTHING_LINKED = "No linked Drive folder you may search (or none readable)."
NO_HITS = "Nothing found in the linked Drive folders."
INVALID = "Invalid search text: 1 to 200 printable characters."


class SearchDriveArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


@dataclass(frozen=True, slots=True)
class SearchPrepared(Prepared):
    laid: Plan
    accesses: dict[uuid.UUID, GoogleAccess]
    text: str
    personal: frozenset[uuid.UUID]  # the person's own connections among them


async def prepare(ctx: ToolContext, args: SearchDriveArgs) -> SearchPrepared | ToolResult:
    try:
        text = ids.search_text(args.query)
    except (ids.InvalidQuery, ids.InvalidId):
        return ToolResult(SOURCE, INVALID, failed=True)
    drive = await drive_of(ctx)
    rows = await drive.folders(MAX_LINKS + 1)
    links = rows[:MAX_LINKS]
    chosen: dict[uuid.UUID, uuid.UUID] = {}
    vias: dict[uuid.UUID, Via] = {}
    for link in links:
        via = await drive.via(link)
        if via is not None:
            chosen[link.id] = via.account_id
            vias[via.account_id] = via
    spaces = frozenset(a for a, v in vias.items() if not v.personal)
    laid = lay_out(links, chosen, spaces, text, over=len(rows) > MAX_LINKS)
    accesses: dict[uuid.UUID, GoogleAccess] = {}
    refused: list[tuple[uuid.UUID, str]] = []
    for account_id in dict.fromkeys(r.account_id for r in laid.requests):
        try:
            access = await drive.access(vias[account_id])
        except NotAuthorized as denied:
            refused.append((account_id, denied.code))
            continue
        except GoogleError:
            continue
        if access is not None:
            accesses[account_id] = access
    await tell_refused(ctx.session, ctx.actor, refused)
    if not accesses:
        return ToolResult(SOURCE, NOTHING_LINKED, failed=True)
    personal = frozenset(a for a, v in vias.items() if v.personal)
    return SearchPrepared(bool(spaces & accesses.keys()), laid, accesses, text, personal)


async def call(prepared: SearchPrepared) -> Searched:
    return await agent_reading.search(prepared.laid, prepared.accesses, prepared.text, HITS)


async def record(ctx: ToolContext, prepared: SearchPrepared, outcome: Searched) -> ToolResult:
    await tell_refused(ctx.session, ctx.actor, outcome.refused)
    if outcome.failed is not None:
        return ToolResult(SOURCE, f"Refused: {outcome.failed}", failed=True)
    drive = await drive_of(ctx)
    seen = await drive.among(list({hit.link_id for hit in outcome.hits}))
    own_space = await drive.personal_space()
    lines: list[str] = []
    spaces: set[uuid.UUID] = set()
    marked = cut = False
    for hit in outcome.hits:
        link = seen.get(hit.link_id)
        if link is None or await locks.locked_chain(ctx.session, ctx.actor.org_id, hit.chain):
            continue
        kind = "folder" if hit.file.is_folder else "file"
        line = (
            f"- {kind} file_id={hit.file.id} name={shown(hit.file.name)} "
            f"type={mime_of(hit.file.mime)} "
            f"(read it with read_drive_file link_id={link.id} file_id={hit.file.id})"
        )
        if not within(lines, line):  # what is shown fits the loop's cut whole
            cut = True
            break
        personal = hit.account_id in prepared.personal
        await note(ctx, link, personal=personal, own_space=own_space, chain=hit.chain)
        marked = marked or personal
        if not personal:
            spaces.add(link.space_id)
        lines.append(line)
    if outcome.truncated or cut:
        lines.append("(not every linked folder could be searched; there may be more)")
    if not lines:
        return ToolResult(SOURCE, NO_HITS)
    if marked:
        lines.insert(0, OWN)
    return ToolResult(SOURCE, "\n".join(lines), spaces=frozenset(spaces))
