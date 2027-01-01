"""`create_document` and `create_spreadsheet` (level 2; Jan, 1 Jan 2027; spec
`2027-01-01-word-und-excel-dateien-design.md`): a Word or an Excel file made from what the
model wrote, by our own makers (`modules/office`; no program runs, nothing is fetched),
put as an attachment on a page (`file_target.py`) with the run's rights.

The file is made and stored before the step's transaction (`file_making.py`); here its row
is written, as the agent's, and told like an upload (`attachment.uploaded`). The result
names the link the model hands on. Nothing of its content stands in an event, a log or an
audit entry."""

from app.core.authorship import acting
from app.core.errors import NotFound
from app.modules.agents.toolbox import file_target
from app.modules.agents.toolbox.base import ToolContext
from app.modules.agents.toolbox.file_args import FileArgs
from app.modules.agents.toolbox.shown import shown
from app.modules.agents.toolbox.writing import by, effect, refusal
from app.modules.wiki.attachments import AttachmentService, StoredAhead
from app.modules.wiki.events import attachment_uploaded
from app.modules.wiki.space_files import SpaceFiles
from app.runtime.loop import ToolResult

SOURCE = "file"
NO_AI_NOTE = (
    " It is locked for AI, because not every AI that reads that space may have what you read."
)
# What would end the link's text or format it (as the chat's `files/message.ts`).
_LABEL = str.maketrans({"[": "(", "]": ")"} | {c: f"\\{c}" for c in "\\`*_<>~"})


async def create_file(ctx: ToolContext, args: FileArgs) -> ToolResult:
    """Both tools' `run`: they differ in what `ahead` made."""
    made = ctx.ahead
    if not isinstance(made, StoredAhead):
        return refusal(SOURCE, f"Not made: {made}")
    target = await file_target.find(ctx, args)
    if isinstance(target, str):
        return refusal(SOURCE, target)
    attrs = {"space": str(target.space_id)}

    async def write() -> ToolResult:
        page = target.page or await SpaceFiles(ctx.session).page(
            ctx.actor, target.space_id, by=by(ctx)
        )
        if page.no_ai:  # a page taken as the one for loose files only now
            raise NotFound(code="page.not_found")
        attachment = await AttachmentService(ctx.session).add_stored(
            ctx.actor, page.id, made, no_ai=target.no_ai, by=by(ctx)
        )
        await attachment_uploaded(ctx.session, acting(ctx.actor, by(ctx)), attachment)
        link = f"[{made.filename.translate(_LABEL)}](/api/attachments/{attachment.id})"
        text = (
            f"The file is made (attachment id={attachment.id}) and lies on the page "
            f"{shown(page.title)} (page id={page.id}). People open it by this link, which "
            f"belongs in your answer as it stands: {link}"
        )
        found = {**attrs, "page": str(page.id), "attachment": str(attachment.id)}
        return ToolResult(SOURCE, text + (NO_AI_NOTE if target.no_ai else ""), found)

    return await effect(ctx, SOURCE, attrs, write)
