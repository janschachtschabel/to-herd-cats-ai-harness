"""`read_drive_file(link_id, file_id, part)` (plan M11 decisions 10, 21; task 17): the
text of a linked file, or of a file below a linked folder (`file_id`, as
`search_drive` names it), by the register of `drive/takeover.py` (a PDF or an Office
file is `drive.conversion_unavailable` here too), through the connection
`agent_access.via` names. A file named below is taken only when the linked folder is
in its chain of parents at Google now (never by the stored walk); the file counts as
locked when its chain is locked anywhere (`drive/locks.py`, I8) and then answers like
an unknown id. At most `MAX_CHARS` (200,000) characters reach the model, in parts that
fit the loop's cut with their header (`part`: `skill_tools.PART_CHARS` of text, the
header's name and type cut, `toolbox/shown.py`, review M11 R17-2), each part read
from Google again (counted)."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.config import get_settings
from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.modules.agents.toolbox.base import Prepared, ToolContext
from app.modules.agents.toolbox.drive_tools import (
    NOT_FOUND,
    OWN,
    SOURCE,
    drive_of,
    mime_of,
    note,
)
from app.modules.agents.toolbox.shown import shown
from app.modules.agents.toolbox.skill_tools import most_parts, split
from app.modules.drive import agent_reading, locks
from app.modules.drive.agent_reading import FileText, ReadFailed
from app.modules.drive.details import tell_refused
from app.modules.drive.takeover import CONVERTERS
from app.runtime.loop import ToolResult

MAX_CHARS = 200_000
MAX_PARTS = most_parts(MAX_CHARS)  # every part `split` can make (review M5 RA5-3)
NO_ACCESS = "No access to this file now (drive.file_not_found)."


class ReadDriveFileArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    link_id: uuid.UUID
    file_id: Annotated[str | None, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,128}$")] = None
    part: Annotated[int, Field(ge=1, le=MAX_PARTS)] = 1


@dataclass(frozen=True, slots=True)
class ReadPrepared(Prepared):
    link_id: uuid.UUID
    linked: str
    named: str | None
    account_id: uuid.UUID
    access: GoogleAccess
    personal: bool
    part: int
    max_bytes: int


def _refused(code: str) -> ToolResult:
    return ToolResult(SOURCE, f"Refused: {code}", failed=True)


async def prepare(ctx: ToolContext, args: ReadDriveFileArgs) -> ReadPrepared | ToolResult:
    drive = await drive_of(ctx)
    link = await drive.link(args.link_id)
    if link is None:
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    named = args.file_id if args.file_id not in (None, link.file_id) else None
    if named is not None and not link.is_folder:
        return _refused("drive.not_a_folder")
    if named is None and (link.is_folder or link.mime not in CONVERTERS):
        return _refused("drive.conversion_unavailable")  # before Google is asked
    via = await drive.via(link)
    if via is None:
        return ToolResult(SOURCE, NO_ACCESS, failed=True)
    try:
        access = await drive.access(via)
    except NotAuthorized as denied:
        await tell_refused(ctx.session, ctx.actor, [(via.account_id, denied.code)])
        access = None
    except GoogleError as error:
        return _refused(error.code)
    if access is None:
        return ToolResult(SOURCE, NO_ACCESS, failed=True)
    max_bytes = get_settings().drive_read_max_bytes
    return ReadPrepared(
        not via.personal,
        link.id,
        link.file_id,
        named,
        via.account_id,
        access,
        via.personal,
        args.part,
        max_bytes,
    )


async def call(prepared: ReadPrepared) -> FileText | ReadFailed:
    return await agent_reading.read_file(
        prepared.access, prepared.linked, prepared.named, prepared.max_bytes
    )


async def record(
    ctx: ToolContext, prepared: ReadPrepared, outcome: FileText | ReadFailed
) -> ToolResult:
    if isinstance(outcome, ReadFailed):
        if outcome.refused:
            await tell_refused(ctx.session, ctx.actor, [(prepared.account_id, outcome.code)])
            return ToolResult(SOURCE, NO_ACCESS, failed=True)
        return _refused(outcome.code)
    drive = await drive_of(ctx)
    link = await drive.link(prepared.link_id)  # still there for the run, unlocked
    if link is None or await locks.locked_chain(ctx.session, ctx.actor.org_id, outcome.chain):
        return ToolResult(SOURCE, NOT_FOUND, failed=True)
    whole = outcome.text.text[:MAX_CHARS]
    cut = outcome.text.truncated or len(outcome.text.text) > MAX_CHARS
    parts = split(whole)
    if prepared.part > len(parts):
        return ToolResult(SOURCE, f"The file has {len(parts)} parts.", failed=True)
    own_space = await drive.personal_space()
    await note(ctx, link, personal=prepared.personal, own_space=own_space, chain=outcome.chain)
    file = outcome.file
    head = f"File {shown(file.name)} ({mime_of(file.mime)}), part {prepared.part} of {len(parts)}"
    if prepared.part < len(parts):
        head += f": call read_drive_file with part={prepared.part + 1} for the rest"
    if cut:
        head += "; the file is longer than what can be read here"
    lines = [OWN] if prepared.personal else []
    lines += [head, "", parts[prepared.part - 1]]
    spaces = frozenset() if prepared.personal else frozenset({link.space_id})
    attrs = {"link": str(link.id), "file": file.id}
    return ToolResult(SOURCE, "\n".join(lines), attrs, spaces)
