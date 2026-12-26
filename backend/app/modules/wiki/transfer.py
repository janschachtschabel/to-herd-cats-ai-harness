"""Importing a Markdown ZIP into a space (spec 9; `space.manage`). An Obsidian vault is
told apart and read by its own rules (`vault/importing.py`); what follows is the other.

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
from app.modules.tags.models import MAX_TAG_NAME_CHARS
from app.modules.tags.repository import tag_repository
from app.modules.tags.schemas import DEFAULT_COLOR
from app.modules.tags.service import TagService
from app.modules.wiki import archive
from app.modules.wiki.attachment_links import Manifest, rewrite_links
from app.modules.wiki.attachments import AttachmentService
from app.modules.wiki.import_files import ImportFile, store_files
from app.modules.wiki.import_layout import ArchiveFile, layout, page_title, title_of
from app.modules.wiki.import_page import read_page
from app.modules.wiki.import_result import ImportResult
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.models import VersionSource as Source
from app.modules.wiki.service import PageService
from app.modules.wiki.siblings import Siblings
from app.modules.wiki.vault.entries import is_vault
from app.modules.wiki.vault.importing import VaultImport

_SESSION_SECONDS = 24 * 60 * 60  # the import's saves fold into each page's first version


class PageImport:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.pages = PageService(session)
        self.tags = TagService(session)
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
        self.made: dict[str, Page] = {}
        self.locks: set[str] = set()  # paths a skipped file locks for AI (`import_page.py`)
        self.tag_ids: dict[str, uuid.UUID] = {}
        self.session_key = f"import:{uuid.uuid4().hex}"
        self.siblings = Siblings()
        self.new_ids: dict[uuid.UUID, uuid.UUID] = {}  # that attachment → the new one
        limit = get_settings().import_max_bytes
        with await spool(stream, limit, code="import.too_large") as body:
            # The whole archive, once, before the rights are read again: no transaction
            # and so no pooled connection waits while clamd works (R18-6).
            await virus_scan.scan(get_settings(), body.chunks())
            await require(self.session, actor, Action.SPACE_MANAGE, space_id)
            await self.session.commit()
            with await asyncio.to_thread(archive.open_archive, body.file) as zipped:
                if await asyncio.to_thread(is_vault, zipped):
                    vault = VaultImport(self.session, actor, space_id, session_key=self.session_key)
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
        duplicate = path in self.made
        if not duplicate and await self.pages.repo(self.actor).by_path(self.space_id, path):
            self.result.skip(file.info, "exists")
            return
        read = await read_page(zipped, file.info)
        refused = "duplicate" if duplicate else read.refused
        if refused is not None:
            self.result.skip(file.info, refused)
            if read.locked:
                self.locks.add(path)
            return
        meta, body = read.meta, read.body
        parent = await self._parents(file)
        title = page_title(meta, body, file.folders[-1])
        page = await self._create(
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
            await self._tag(page, tags)

    async def _parents(self, file: ArchiveFile) -> Page | None:
        """The page above the file's, made empty where the archive has none."""
        parent: Page | None = None
        for depth in range(1, len(file.slugs)):
            path = "/".join(file.slugs[:depth])
            page = self.made.get(path) or await self.pages.repo(self.actor).by_path(
                self.space_id, path
            )
            if page is None:
                name = file.folders[depth - 1]
                page = await self._create(
                    parent, file.slugs[depth - 1], title_of(name), "", None, False
                )
            parent = page
        return parent

    async def _create(
        self,
        parent: Page | None,
        slug: str,
        title: str,
        body: str,
        status: object,
        no_ai: bool,
        properties: str = "",
    ) -> Page:
        path = f"{parent.path}/{slug}" if parent else slug
        no_ai = no_ai or path in self.locks
        page = await self.pages.create(
            self.actor,
            self.space_id,
            parent.id if parent else None,
            title,
            body,
            slug=slug,
            source=Source.IMPORT,
            session_key=self.session_key,
            siblings=self.siblings,
            publish=status != PageStatus.DRAFT,  # if its parent is published
            no_ai=no_ai,
            properties=properties,
        )
        self.made[page.path] = page
        self.result.created += 1
        self.result.locked += page.no_ai
        return page

    async def _tag(self, page: Page, names: list[str]) -> None:
        clean = list(
            dict.fromkeys(n.strip() for n in names if 0 < len(n.strip()) <= MAX_TAG_NAME_CHARS)
        )
        missing = [n for n in clean if n.lower() not in self.tag_ids]
        found = await tag_repository(self.session, self.actor).usable_in(self.space_id, missing)
        for tag in sorted(found, key=lambda t: t.space_id is None):  # system tags win
            self.tag_ids[tag.name.lower()] = tag.id
        for name in missing:
            if name.lower() not in self.tag_ids:
                tag = await self.tags.create(self.actor, name, DEFAULT_COLOR, self.space_id)
                self.tag_ids[name.lower()] = tag.id
        ids = [self.tag_ids[n.lower()] for n in clean]
        await self.tags.set_on_new_page(self.actor, page, ids)

    async def _attachment(self, file: ImportFile, manifest: Manifest) -> None:
        page = self.made.get(file.page_path)
        if page is None:  # not made: skipped, or there already
            self.result.skip(file.info, "no_page")
            return
        no_ai = manifest.locks(file.entry) or file.page_path in self.locks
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
        for page in self.made.values():
            content = rewrite_links(page.content_md, self.new_ids)
            if content != page.content_md:
                await self.pages.update(
                    self.actor,
                    page.id,
                    content_md=content,
                    version=page.version,
                    source=Source.IMPORT,
                    session_key=self.session_key,
                    coalesce_seconds=_SESSION_SECONDS,
                )
