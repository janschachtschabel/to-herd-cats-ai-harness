"""Importing a bundle in the Open Knowledge Format from a ZIP (`transfer.py` has checked
the right, read and scanned the archive).

Every concept becomes the page at its path, titled as it says; one without a `type` too, as
a reader of bundles takes what it finds. A folder without a concept of its name becomes a
page with what its `index.md` says. Every other file becomes an attachment of the page its
place names, as the app writes bundles, else of the first page that links it, else of the
page for loose files. Links are pointed at the pages and files made, once all are there;
what leads to nothing stays as written.

What is there already stays as it is, and links lead to it. Files are stored first,
outside any transaction; then everything is made in one. The import only ever locks for AI,
and in doubt; the files of a draft that is left out stay out, as readers would see them."""

import asyncio
import uuid
import zipfile
from dataclasses import dataclass, replace

from uuid_utils.compat import uuid7

from app.core.access import Action, require
from app.core.access_repository import remembered_facts
from app.core.errors import AppError
from app.core.slug import slugify
from app.core.storage import StorageUnavailable
from app.modules.wiki import filetypes
from app.modules.wiki.attachments import AttachmentService, StoredAhead
from app.modules.wiki.import_files import Unreadable, entry_chunks
from app.modules.wiki.import_layout import ATTACHMENTS, SLUG_CHARS, title_of
from app.modules.wiki.import_pages import PageMaker
from app.modules.wiki.models import (
    MAX_CONTENT_CHARS,
    MAX_TITLE_CHARS,
    Page,
    PageStatus,
)
from app.modules.wiki.okf.bundle import Bundle, fill, text_of
from app.modules.wiki.okf.concept import Concept
from app.modules.wiki.okf.links import Targets, from_okf
from app.modules.wiki.okf.paths import NOTE
from app.modules.wiki.okf.reading import LISTING, Listings, folders_of, read_all
from app.modules.wiki.space_files import SpaceFiles
from app.modules.wiki.vault import links, notes


@dataclass(frozen=True, slots=True)
class _File:
    info: zipfile.ZipInfo
    id: uuid.UUID
    stored: StoredAhead


@dataclass(frozen=True, slots=True)
class _New:
    page: Page
    file: str  # its path, from which its links lead
    info: zipfile.ZipInfo | None


class OkfImport:
    def __init__(self, maker: PageMaker) -> None:
        self.maker, self.result = maker, maker.result
        self.session, self.actor, self.space_id = maker.session, maker.actor, maker.space_id
        self.attachments = AttachmentService(maker.session)
        self.at: dict[str, Page] = {}  # the page at each path of the bundle
        self.new: dict[uuid.UUID, _New] = {}
        self.shown: dict[uuid.UUID, list[Page]] = {}  # the new pages that link a file
        self.kept_out: dict[str, str] = {}  # drafts left out, with the reason
        self.doubt = False  # a locked concept is left out: whose files are they?

    async def run(self, zipped: zipfile.ZipFile, bundle: Bundle) -> None:
        """The caller's transaction is committed."""
        await asyncio.to_thread(fill, bundle, zipped, self.result.skip)
        listings = await asyncio.to_thread(Listings.read, zipped, bundle)
        said = set(bundle.listings) - set(bundle.concepts) - listings.ours - {""}
        files_said = {f"{folder}/{LISTING}": folder for folder in said}
        self.read = await asyncio.to_thread(read_all, zipped, bundle, files_said)
        for path in bundle.too_deep:
            self.kept_out[path] = "too_deep"
            self.doubt = self.doubt or self.read[path].unread or self.read[path].concept.no_ai
        files = await self._store(zipped, bundle)
        await require(self.session, self.actor, Action.SPACE_MANAGE, self.space_id)
        with remembered_facts(self.session):
            folders = folders_of(bundle.concepts) | (set(bundle.listings) - {""})
            folders |= folders_of(folders)
            for path in sorted(folders | set(bundle.concepts), key=listings.order):
                info = bundle.concepts.get(path)
                if info is None or not await self._concept(zipped, path, info):
                    await self._folder(zipped, path, path in folders, bundle, listings)
                elif path in bundle.listings and path not in listings.ours:
                    self.result.skip(bundle.listings[path], "reserved")
            await self._link(files)
            await self._attach(files, bundle)

    async def _store(self, zipped: zipfile.ZipFile, bundle: Bundle) -> dict[str, _File]:
        """The bundle's files, stored; a store that fails fails the import."""
        files: dict[str, _File] = {}
        for path, info in bundle.files.items():
            name, chunks = path.rpartition("/")[2], entry_chunks(zipped, info)
            try:
                stored = await self.attachments.store_ahead(self.actor, name, chunks)
            except Unreadable:
                self.result.skip(info, "unreadable")
            except StorageUnavailable:
                raise
            except AppError as error:
                self.result.skip(info, error.code.rpartition(".")[2])
            else:
                files[path] = _File(info, uuid7(), stored)
        await self.session.commit()
        return files

    # --- pages -----------------------------------------------------------------------

    async def _place(self, path: str) -> tuple[Page | None, str, Page | None]:
        """(the page above, the slug, the page that was there before)."""
        folder, _, name = path.rpartition("/")
        parent, slug = self.at.get(folder), slugify(name, max_length=SLUG_CHARS)
        there = await self.maker.there(f"{parent.path}/{slug}" if parent else slug)
        return parent, slug, None if there and there.id in self.new else there

    async def _concept(self, zipped: zipfile.ZipFile, path: str, info: zipfile.ZipInfo) -> bool:
        """Whether a page is at the path now."""
        read, (parent, slug, there) = self.read[path], await self._place(path)
        concept, refused = read.concept, "exists" if there else read.refused
        if refused is None:
            await self._make(zipped, path, info, concept, path + NOTE, parent, slug)
            return True
        self.result.skip(info, refused)
        unread = read.unread and not there
        if unread or concept.no_ai:
            self.doubt = True
            self.maker.locks.add(f"{parent.path}/{slug}" if parent else slug)
        if there:
            self.at[path] = there
        if unread or (concept.draft and not (there and there.status == PageStatus.DRAFT)):
            self.kept_out[path] = refused
        return there is not None

    async def _folder(
        self,
        zipped: zipfile.ZipFile,
        path: str,
        is_folder: bool,
        bundle: Bundle,
        listings: Listings,
    ) -> None:
        """The page of a folder that has no concept, or one that is left out."""
        if not is_folder:
            return
        parent, slug, there = await self._place(path)
        if there is not None:
            self.at[path] = there
            return
        file, name = f"{path}/{LISTING}", listings.name.get(path)
        name = (name or title_of(path.rpartition("/")[2]))[:MAX_TITLE_CHARS]
        read, info = self.read.get(file), bundle.listings.get(path)
        if read and info and not read.refused:
            concept = read.concept if read.titled else replace(read.concept, title=name)
            await self._make(zipped, path, info, concept, file + NOTE, parent, slug)
            return
        locked = read is not None and (read.unread or read.concept.no_ai)
        if read and info and read.refused:
            self.result.skip(info, read.refused)
        self._made(path, await self.maker.create(parent, slug, name, "", None, locked), file + NOTE)

    async def _make(
        self,
        zipped: zipfile.ZipFile,
        path: str,
        info: zipfile.ZipInfo,
        concept: Concept,
        file: str,
        parent: Page | None,
        slug: str,
    ) -> None:
        text, _ = await asyncio.to_thread(text_of, zipped, info)
        page = await self.maker.create(
            parent,
            slug,
            concept.title,
            notes.split(text)[1],
            PageStatus.DRAFT if concept.draft else None,
            concept.no_ai,
            concept.properties,
        )
        if concept.tags:
            await self.maker.tag(page, concept.tags)
        self._made(path, page, file, info)

    def _made(self, path: str, page: Page, file: str, info: zipfile.ZipInfo | None = None) -> None:
        self.at[path] = page
        self.new[page.id] = _New(page, file, info)

    # --- links and files -------------------------------------------------------------

    async def _link(self, files: dict[str, _File]) -> None:
        targets = Targets(
            {path: page.id for path, page in self.at.items()},
            {
                path: links.FileRef(
                    file.id, path.rpartition("/")[2], filetypes.is_picture(file.stored.mime)
                )
                for path, file in files.items()
            },
        )
        for new in self.new.values():
            content = await asyncio.to_thread(from_okf, new.page.content_md, new.file, targets)
            for id_ in links.linked(content):
                self.shown.setdefault(id_, []).append(new.page)
            if len(content) <= MAX_CONTENT_CHARS:
                await self.maker.rewrite(new.page, content)
            elif new.info is not None:
                self.result.skip(new.info, "links_left")

    async def _attach(self, files: dict[str, _File], bundle: Bundle) -> None:
        loose: uuid.UUID | None = None
        for path, file in files.items():
            on = self.shown.get(file.id, [])
            named = path.removeprefix(f"{ATTACHMENTS}/").rpartition("/")[0]
            there = self.at.get(named) if path.startswith(f"{ATTACHMENTS}/") else None
            if there is not None and there.id in self.new and named not in self.kept_out:
                home = there.id
            elif on:  # a draft would hide it from those who see it on another page
                home = min(on, key=lambda p: p.status != PageStatus.PUBLISHED).id
            elif path.startswith(f"{ATTACHMENTS}/") and (named in self.kept_out or there):
                self.result.skip(file.info, self.kept_out.get(named, "exists"))
                continue
            else:
                if loose is None:
                    loose = (await SpaceFiles(self.session).page(self.actor, self.space_id)).id
                home = loose
            no_ai = bundle.locks(path) or any(p.no_ai for p in on) or (self.doubt and not on)
            await self.attachments.add_stored(
                self.actor, home, file.stored, no_ai=no_ai, attachment_id=file.id
            )
            self.result.attachments += 1
            self.result.locked += no_ai
