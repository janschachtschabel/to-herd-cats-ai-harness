"""„Als Seite anlegen“ (plan M5 rest, decision 8, task 4): a converted file's text
made a draft page, a copy at that moment; the file stays where it is.

- Who: whoever reads the file's page (else 404 `attachment.not_found`, as for an id
  nobody has, U2) and holds `page.create` in the target space (an unseen one 404
  `space.not_found`), judged before the text is read.
- What: only a conversion `done` (409 `attachment.not_converted` with `details.state`;
  a file without one 404 `attachment.not_convertible`).
- The page: `PageService.create` as a draft with an import's version
  (`VersionSource.IMPORT`: no page event, so no mention or reference in the text
  tells anyone), titled by `title` or the file's name without its last extension
  (format characters such as bidi marks dropped, controls as spaces, white space folded, at most 200
  characters; nothing left 422 `attachment.title_invalid`), locked for AI when the
  file or its page is (the lock follows the content, as M11 I8). Two calls make two
  pages (the slug gets a suffix).
- Audit `attachment.taken_over` on the attachment: the new page's id, its space and
  the lock; never the file's name or text (U1). The page's own `page.created` audit
  names its path, as for every page."""

import unicodedata
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import Conflict, ValidationFailed
from app.modules.audit.recorder import record
from app.modules.wiki.conversion_models import ConversionState
from app.modules.wiki.conversions import ConversionService, reach
from app.modules.wiki.models import MAX_TITLE_CHARS, Page, VersionSource
from app.modules.wiki.service import PageService

TAKEN_OVER = "attachment.taken_over"


def title_from(filename: str) -> str:
    """The file's name without its last extension (`bericht 2026.final.csv` →
    `bericht 2026.final`); a name that only is an extension (`.csv`) stays whole."""
    stem, dot, _ = filename.rpartition(".")
    return stem if dot and stem else filename


def cleaned_title(raw: str) -> str:
    """NFC; format characters (bidi marks, zero widths) dropped; controls and line or
    paragraph separators as spaces; white space folded; at most 200 characters."""
    kept = (
        "" if unicodedata.category(c) == "Cf" else " " if unicodedata.category(c)[0] in "CZ" else c
        for c in unicodedata.normalize("NFC", raw)
    )
    title = " ".join("".join(kept).split())[:MAX_TITLE_CHARS].strip()
    if not title:
        raise ValidationFailed(code="attachment.title_invalid")
    return title


class AsPage:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        actor: Actor,
        attachment_id: uuid.UUID,
        *,
        space_id: uuid.UUID,
        parent_id: uuid.UUID | None,
        title: str | None,
    ) -> tuple[Page, bool]:
        """The new draft and whether it holds less than the file (`truncated`)."""
        attachment, source = await reach(self.session, actor, attachment_id)
        await require(self.session, actor, Action.PAGE_CREATE, space_id)
        named = cleaned_title(title if title is not None else title_from(attachment.filename))
        conversions = ConversionService(self.session)
        row = await conversions.row(attachment_id, text=True)
        if row.state != ConversionState.DONE or row.markdown is None:
            raise Conflict(code="attachment.not_converted", details={"state": row.state})
        locked = attachment.no_ai or source.no_ai
        page = await PageService(self.session).create(
            actor,
            space_id,
            parent_id,
            named,
            row.markdown,
            source=VersionSource.IMPORT,
            no_ai=locked,
        )
        details = {"page_id": str(page.id), "space_id": str(space_id), "no_ai": locked}
        await record(self.session, actor, TAKEN_OVER, "attachment", attachment.id, details)
        return page, row.truncated
