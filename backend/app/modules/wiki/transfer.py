"""Importing a Markdown ZIP into a space (spec 9; `space.manage`). An Obsidian vault is
told apart and read by its own rules (`vault/importing.py`), and so is a bundle in the Open
Knowledge Format (`okf/importing.py`); what follows is the other.

Every `.md` file becomes a page at the path of its folders and name (`a/b.md` and
`a/b/index.md` are both `a/b`), titled by front matter, first heading or file name.
Folders without a file of their own become empty pages. Files under
`_attachments/<page path>/` become attachments of the pages made here. Pages are made
through `PageService` (versions with source `import`), tags and attachments through
their services, so every rule holds: a page is published (front matter `status`,
default `published`) only below a published parent, else it stays a draft. Links to
attachments the archive brought (`_attachments/manifest.json`) are pointed at the new
attachments afterwards, folded into the page's first version (`attachment_links.py`).
A page or file the archive names as locked for AI arrives locked, in doubt too
(`import_layout.locked`, `Manifest.locks`; audit AU2-1), and so do the attachments of a
page whose own file is skipped (`import_page.py`): an import only ever locks.

What cannot be imported is skipped with a reason; the archive itself is read
defensively (`archive.py`), its layout in `import_layout.py`. Its files are stored first,
outside any transaction (`import_files.py`); then pages and rows are made in one
transaction, which asks no store. It reads the archive's pages from the local spool
while it is open: an import is whole or not at all.
"""

import asyncio
import uuid
import zipfile
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import virus_scan
from app.core.access import Action, Actor, require
from app.core.access_repository import remembered_facts
from app.core.config import get_settings
from app.core.uploads import spool
from app.modules.audit.recorder import record
from app.modules.wiki import archive
from app.modules.wiki.attachment_links import Manifest, rewrite_links
from app.modules.wiki.attachments import AttachmentService
from app.modules.wiki.events import space_imported
from app.modules.wiki.import_files import ImportFile, store_files
from app.modules.wiki.import_layout import ArchiveFile, layout, page_title, title_of
from app.modules.wiki.import_page import read_page
from app.modules.wiki.import_pages import PageMaker
from app.modules.wiki.import_result import ImportResult
from app.modules.wiki.models import Page
from app.modules.wiki.okf.bundle import bundle_of
from app.modules.wiki.okf.importing import OkfImport
from app.modules.wiki.vault.entries import is_vault
from app.modules.wiki.vault.importing import VaultImport

_SESSION_SECONDS = 24 * 60 * 60  # the import's saves fold into each page's first version


class PageImport:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.attachments = AttachmentService(session)

    async def import_zip(
        self, actor: Actor, space_id: uuid.UUID, stream: AsyncIterator[bytes]
    ) -> ImportResult:
        """Rights first: nothing is read from someone who may not import. The body is
        read and scanned with no transaction open (no pooled connection held); the
        rights are checked again afterwards."""
        await require(self.session, actor, Action.SPACE_MANAGE, space_id)
        await self.session.commit()
        self.actor, self.space_id = actor, space_id
        self.result = ImportResult()
        self.maker = PageMaker(self.session, actor, space_id, self.result)
        self.new_ids: dict[uuid.UUID, uuid.UUID] = {}  # that attachment → the new one
        limit = get_settings().import_max_bytes
        with await spool(stream, limit, code="import.too_large") as body:
            # The whole archive, once, before the rights are read again: no transaction
            # and so no pooled connection waits while clamd works (R18-6).
            await virus_scan.scan(get_settings(), body.chunks())
            await require(self.session, actor, Action.SPACE_MANAGE, space_id)
            await self.session.commit()
            with await asyncio.to_thread(archive.open_archive, body.file) as zipped:
                if (bundle := await asyncio.to_thread(bundle_of, zipped)) is not None:
                    await OkfImport(self.maker).run(zipped, bundle)
                elif await asyncio.to_thread(is_vault, zipped):
                    key = self.maker.session_key
                    vault = VaultImport(self.session, actor, space_id, session_key=key)
                    self.result = await vault.run(zipped)
                else:
                    await self._import(zipped)
        details = {
            "created": self.result.created,
            "attachments": self.result.attachments,
            "locked": self.result.locked,
            "skipped": len(self.result.skipped),
        }
        await record(self.session, actor, "space.imported", "space", space_id, details)
        if self.result.created or self.result.attachments:
            await space_imported(self.session, actor, space_id)
        return self.result

    async def _import(self, zipped: zipfile.ZipFile) -> None:
        skip = self.result.skip
        found = layout(zipped, skip)
        files = await store_files(self.attachments, self.actor, zipped, found, skip)
        # One operation in one transaction: rights as checked now, slugs and
        # order per parent read once (thousands of pages, review M2 R19).
        await require(self.session, self.actor, Action.SPACE_MANAGE, self.space_id)
        with remembered_facts(self.session):
            for page in found.files:
                await self._page(zipped, page)
            for file in files:
                await self._attachment(file, found.manifest)
            await self._relink()

    async def _page(self, zipped: zipfile.ZipFile, file: ArchiveFile) -> None:
        path = "/".join(file.slugs)
        duplicate = path in self.maker.made
        if not duplicate and await self.maker.there(path):
            self.result.skip(file.info, "exists")
            return
        read = await read_page(zipped, file.info)
        refused = "duplicate" if duplicate else read.refused
        if refused is not None:
            self.result.skip(file.info, refused)
            if read.locked:
                self.maker.locks.add(path)
            return
        meta, body = read.meta, read.body
        parent = await self._parents(file)
        title = page_title(meta, body, file.folders[-1])
        page = await self.maker.create(
            parent,
            file.slugs[-1],
            title,
            body,
            meta.get("status"),
            read.locked,
            read.properties,
        )
        tags = meta.get("tags")
        if isinstance(tags, list) and tags:
            await self.maker.tag(page, tags)

    async def _parents(self, file: ArchiveFile) -> Page | None:
        """The page above the file's, made empty where the archive has none."""
        parent: Page | None = None
        for depth in range(1, len(file.slugs)):
            path = "/".join(file.slugs[:depth])
            page = await self.maker.there(path)
            if page is None:
                name = file.folders[depth - 1]
                page = await self.maker.create(
                    parent, file.slugs[depth - 1], title_of(name), "", None, False
                )
            parent = page
        return parent

    async def _attachment(self, file: ImportFile, manifest: Manifest) -> None:
        page = self.maker.made.get(file.page_path)
        if page is None:  # not made: skipped, or there already
            self.result.skip(file.info, "no_page")
            return
        no_ai = manifest.locks(file.entry) or file.page_path in self.maker.locks
        attachment = await self.attachments.add_stored(
            self.actor, page.id, file.stored, no_ai=no_ai
        )
        self.result.attachments += 1
        self.result.locked += no_ai
        old = manifest.listed.get(file.entry)
        if old is not None:
            self.new_ids[old] = attachment.id

    async def _relink(self) -> None:
        """Links to the attachments brought in point at the new ones."""
        for page in self.maker.made.values():
            await self.maker.rewrite(page, rewrite_links(page.content_md, self.new_ids))
