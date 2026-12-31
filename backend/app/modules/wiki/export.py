"""Exporting a space as a Markdown ZIP, or one page as a `.md` file (spec 9).

The archive has one `<path>.md` per page the actor may read (drafts only with
`page.edit`), with front matter `title`, `status` and `tags` (names), and each page's
attachments under `_attachments/<path>/<file name>`, listed with their ids in
`_attachments/manifest.json` (`attachment_links.py`). `transfer.py` reads it back. The
lock for AI goes with it (audit AU2-1): a locked page has `no_ai: true` in its front
matter, a locked file its id in the manifest; in a space whose AI policy is `none`
every page and file counts as locked.
Pages are read in batches of the tree, each in a transaction of its own that judges
the rights anew and ends before the batch's files are read: no pooled connection waits
for the store (audit AU3-3). The archive is written to a temporary file, not held in
memory.
"""

import asyncio
import uuid
import zipfile
from dataclasses import dataclass
from typing import IO, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require, sees_drafts
from app.core.slug import slugify
from app.core.spool import spooled_file
from app.core.storage import Storage, get_storage
from app.modules.spaces.service import SpaceService
from app.modules.tags.models import SubjectType, Tag
from app.modules.tags.repository import tag_repository
from app.modules.wiki import frontmatter
from app.modules.wiki.attachment_links import MANIFEST, Manifest, manifest_json
from app.modules.wiki.attachments_repository import AttachmentRepository
from app.modules.wiki.export_files import copy_stored
from app.modules.wiki.import_layout import ATTACHMENTS, LED, NO_AI
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.okf.exporting import OkfExport
from app.modules.wiki.vault import notes
from app.modules.wiki.vault.exporting import VaultExport
from app.modules.wiki.visibility import PageReader

BATCH = 100
Form = Literal["markdown", "obsidian", "okf"]
_SPOOL_BYTES = 1024 * 1024


@dataclass
class Export:
    filename: str
    file: IO[bytes]  # from the start; whoever sends it closes it
    size: int


def page_markdown(page: Page, tags: list[Tag], *, locked: bool) -> str:
    """`locked`: the page or its whole space is closed to AI."""
    meta: dict[str, str | list[str] | bool] = {
        "title": page.title,
        "status": str(page.status),
        "tags": [t.name for t in tags],
    }
    if locked:
        meta[NO_AI] = True
    return frontmatter.serialise(meta, page.content_md, properties=notes.rest(page.properties, LED))


def _archive_name(filename: str, taken: set[str]) -> str:
    """A file name safe inside an archive and unique among `taken`."""
    name = filename if not filename.startswith(".") else f"_{filename}"
    stem, dot, ext = name.rpartition(".")
    stem, ext = (stem, f".{ext}") if dot and stem else (name, "")
    counter, candidate = 2, name
    while candidate in taken:
        candidate, counter = f"{stem} ({counter}){ext}", counter + 1
    taken.add(candidate)
    return candidate


class PageExport:
    def __init__(self, session: AsyncSession, storage: Storage | None = None) -> None:
        self.session = session
        self.reader = PageReader(session)
        self.storage = storage or get_storage()

    async def export_page(self, actor: Actor, page_id: uuid.UUID) -> tuple[str, str]:
        """(file name, Markdown) of a page the actor may read."""
        page = await self.reader.readable(actor, page_id)
        locked = page.no_ai or await self.reader.repo(actor).closed_to_ai(page.space_id)
        tags = await tag_repository(self.session, actor).tags_for(SubjectType.PAGE, [page.id])
        return f"{page.slug}.md", page_markdown(page, tags.get(page.id, []), locked=locked)

    async def export_space(
        self, actor: Actor, space_id: uuid.UUID, form: Form = "markdown"
    ) -> Export:
        """`obsidian`: a vault (`vault/exporting.py`); `okf`: a bundle in the Open Knowledge
        Format (`okf/exporting.py`)."""
        space = await SpaceService(self.session).get(actor, space_id)
        file = spooled_file(_SPOOL_BYTES)
        try:
            with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as zipped:
                if form == "obsidian":
                    await VaultExport(self.session, actor, space_id, self.storage).write(zipped)
                elif form == "okf":
                    okf = OkfExport(self.session, actor, space_id, self.storage)
                    await okf.write(zipped, space.name)
                else:
                    await self._write(actor, space_id, zipped)
            size = file.tell()
        except BaseException:
            file.close()
            raise
        kind = "" if form == "markdown" else f"-{form}"  # told apart among the downloads
        return Export(f"{slugify(space.name)}{kind}.zip", file, size)

    async def _write(
        self,
        actor: Actor,
        space_id: uuid.UUID,
        zipped: zipfile.ZipFile,
    ) -> None:
        manifest = Manifest()
        pages = self.reader.repo(actor)
        attachments = AttachmentRepository(self.session, self.reader.scope(actor))
        tags = tag_repository(self.session, actor)
        after: tuple[str, uuid.UUID] | None = None
        while True:
            await require(self.session, actor, Action.SPACE_READ, space_id)
            drafts = await sees_drafts(self.session, actor, space_id)
            batch = await pages.tree_page(space_id, drafts=drafts, after=after, limit=BATCH)
            ids = [p.id for p in batch]
            tagged = await tags.tags_for(SubjectType.PAGE, ids)
            files: dict[uuid.UUID, list[Attachment]] = {}
            for attachment in await attachments.of_pages(ids):
                files.setdefault(attachment.page_id, []).append(attachment)
            closed = await pages.closed_to_ai(space_id)
            await self.session.commit()  # nothing is held while the store answers
            if not batch:
                break
            for page in batch:
                text = page_markdown(page, tagged.get(page.id, []), locked=closed or page.no_ai)
                await asyncio.to_thread(zipped.writestr, f"{page.path}.md", text)
                taken: set[str] = set()
                for attachment in files.get(page.id, []):
                    name = f"{ATTACHMENTS}/{page.path}/{_archive_name(attachment.filename, taken)}"
                    if await copy_stored(self.storage, attachment.storage_key, name, zipped):
                        manifest.listed[name] = attachment.id
                        if closed or attachment.no_ai:
                            manifest.locked.add(attachment.id)
            after = (batch[-1].path, batch[-1].id)
        if manifest.listed:
            zipped.writestr(MANIFEST, manifest_json(manifest))
