"""`read_attachment(attachment_id, part)` (plan M5 rest, task 5, decision 10): an
attachment's converted text, as `search` names a file hit, only where its page is
readable for the run and AI may read the attachment (`wiki/file_reading.for_ai`);
anything else answers like an unknown id. An attachment whose conversion is not done
answers the same, with its state as a code (`not converted`). At most `MAX_CHARS`
(200,000) characters reach the model, in parts that fit the loop's cut with their
header (`skill_tools.split`; names quoted and cut, `toolbox/shown.py`; `MAX_PARTS`
every part `split` can make of them, review M5 RA5-3/RA5-4), framed
`<untrusted source="file">`. Noted like `read_page` (the page, its space; a draft's
space by the host) and in `Reads.attachments` as soon as the file is found, before
its state or length is told (review M5 RA5-1), so a lock of the file or its page
since blocks the run (`ReadRepository.now`). Over `/mcp` too (`mcp_tools/exposed.READ_TOOLS`)."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import NotFound
from app.modules.agents.toolbox.base import NOT_FOUND, CallContext
from app.modules.agents.toolbox.shown import shown
from app.modules.agents.toolbox.skill_tools import most_parts, split
from app.modules.wiki import file_reading
from app.runtime.loop import ToolResult

SOURCE = "file"
MAX_CHARS = 200_000
MAX_PARTS = most_parts(MAX_CHARS)  # every part `split` can make (review M5 RA5-3)


class ReadAttachmentArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attachment_id: uuid.UUID
    part: Annotated[int, Field(ge=1, le=MAX_PARTS)] = 1


async def read_attachment(ctx: CallContext, args: ReadAttachmentArgs) -> ToolResult:
    attrs = {"id": str(args.attachment_id)}
    try:
        found, page = await file_reading.for_ai(ctx.session, ctx.actor, args.attachment_id)
    except NotFound:
        return ToolResult(SOURCE, NOT_FOUND, attrs)
    # Noted before any answer tells of the file (its state, its length): a space whose
    # policy shuts the run's connection out ends the run before the next model call
    # (review M5 RA5-1).
    ctx.reads.spaces.add(page.space_id)
    ctx.reads.pages.add(page.id)
    ctx.reads.attachments.add(found.id)
    spaces = frozenset({page.space_id})
    if found.markdown is None:
        state = found.state or "none"
        text = f"{NOT_FOUND} The file is not converted ({state})."
        return ToolResult(SOURCE, text, attrs, spaces)
    whole = found.markdown[:MAX_CHARS]
    cut = found.truncated or len(found.markdown) > MAX_CHARS
    parts = split(whole)
    if args.part > len(parts):
        return ToolResult(SOURCE, f"The file has {len(parts)} parts.", attrs, spaces)
    head = (
        f"File {shown(found.filename)} on page {shown(page.title)} (page_id={page.id}), "
        f"part {args.part} of {len(parts)}"
    )
    if args.part < len(parts):
        head += f": call read_attachment with part={args.part + 1} for the rest"
    if cut:
        head += "; the file is longer than what can be read here"
    text = f"{head}\n\n{parts[args.part - 1]}"
    return ToolResult(SOURCE, text, attrs, spaces)
