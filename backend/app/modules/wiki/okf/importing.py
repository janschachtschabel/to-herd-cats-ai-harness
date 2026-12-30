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
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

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
    MAX_PROPERTIES_CHARS,
    MAX_TITLE_CHARS,
    Page,
    PageStatus,
)
from app.modules.wiki.okf.bundle import INDEX, Bundle, fill, text_of
from app.modules.wiki.okf.concept import Concept, read_concept
from app.modules.wiki.okf.index import is_listing, listed_in
from app.modules.wiki.okf.links import Targets, from_okf
from app.modules.wiki.okf.paths import NOTE, key
from app.modules.wiki.space_files import SpaceFiles
from app.modules.wiki.vault import links, names, notes


@dataclass(frozen=True, slots=True)
class _File:
    info: zipfile.ZipInfo
    id: uuid.UUID
    stored: StoredAhead


@dataclass(frozen=True, slots=True)
class _Read:
    """A concept's file, read before anything is written; its body is read again then."""

    concept: Concept
    refused: str | None
    unread: bool  # nothing of its text is known


def _read(zipped: zipfile.ZipFile, bundle: Bundle) -> dict[str, _Read]:
    found = {}
    for path, info in (bundle.concepts | bundle.too_deep).items():
        text, refused = text_of(zipped, info)
        concept = read_concept(text, path.rpartition("/")[2])
        refused = refused or _refused(concept)
        found[path] = _Read(replace(concept, body=""), refused, bool(refused) and not text)
    return found


@dataclass
class _Listings:
    """What the `index.md` files say: their text, and of each page its place and name."""

    text: dict[str, str] = field(default_factory=dict)
    rank: dict[str, int] = field(default_factory=dict)
    name: dict[str, str] = field(default_factory=dict)
    ours: set[str] = field(default_factory=set)  # those that say nothing of their own

    @classmethod
    def read(cls, zipped: zipfile.ZipFile, bundle: Bundle) -> "_Listings":
        found = cls()
        for folder, info in bundle.listings.items():
            text, refused = text_of(zipped, info)
            if refused is None:
                found.text[folder] = text = notes.split(text)[1]
                if bundle.own and is_listing(text):
                    found.ours.add(folder)
                for at, (path, name) in enumerate(listed_in(text, folder)):
                    if path.rpartition("/")[0] == folder:
                        found.rank[path] = at
                        found.name[path] = name
        return found

    def order(self, path: str) -> tuple[int, int, list[tuple[bool, int, str, str]]]:
        """The upper ones first, then as listed, then by name: `2` before `10`."""
        natural = names.natural(key(path))
        return path.count("/"), self.rank.get(path, len(self.rank)), natural


def _folders(paths: Iterable[str]) -> set[str]:
    return {
        "/".join(parts[:depth])
        for parts in (path.split("/") for path in paths)
        for depth in range(1, len(parts))
    }


def _refused(concept: Concept) -> str | None:
    words = [concept.title, concept.properties, *concept.tags]
    if any("\x00" in w or w != w.encode("utf-8", "replace").decode() for w in words):
        return "invalid_text"  # written as an escape
    if len(concept.body) > MAX_CONTENT_CHARS or len(concept.properties) > MAX_PROPERTIES_CHARS:
        return "too_large"
    return None


class OkfImport:
    def __init__(self, maker: PageMaker) -> None:
        self.maker, self.result = maker, maker.result
        self.session, self.actor, self.space_id = maker.session, maker.actor, maker.space_id
        self.attachments = AttachmentService(maker.session)
        self.at: dict[str, Page] = {}  # the page at each path of the bundle
        self.new: dict[uuid.UUID, tuple[Page, str]] = {}  # those made, with their file's path
        self.kept_out: dict[str, str] = {}  # drafts left out, with the reason
        self.doubt = False  # a locked concept is left out: whose files are they?

    async def run(self, zipped: zipfile.ZipFile, bundle: Bundle) -> None:
        """The caller's transaction is committed."""
        await asyncio.to_thread(fill, bundle, zipped, self.result.skip)
        listings = await asyncio.to_thread(_Listings.read, zipped, bundle)
        self.read = await asyncio.to_thread(_read, zipped, bundle)
        for path in bundle.too_deep:
            self.kept_out[path] = "too_deep"
            self.doubt = self.doubt or self.read[path].unread or self.read[path].concept.no_ai
        files = await self._store(zipped, bundle)
        await require(self.session, self.actor, Action.SPACE_MANAGE, self.space_id)
        with remembered_facts(self.session):
            folders = _folders(bundle.concepts) | (set(bundle.listings) - {""})
            folders |= _folders(folders)
            for path in sorted(folders | set(bundle.concepts), key=listings.order):
                info = bundle.concepts.get(path)
                if info is None or not await self._concept(zipped, path, info):
                    await self._folder(path, path in folders, bundle, listings)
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
            self._made(path, page, path + NOTE)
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
        self, path: str, is_folder: bool, bundle: Bundle, listings: _Listings
    ) -> None:
        """The page of a folder that has no concept, or one that is left out."""
        if not is_folder:
            return
        parent, slug, there = await self._place(path)
        if there is not None:
            self.at[path] = there
            return
        name = listings.name.get(path) or title_of(path.rpartition("/")[2])
        text = "" if path in listings.ours else listings.text.get(path, "")
        if "\x00" in text or len(text) > MAX_CONTENT_CHARS:
            self.result.skip(bundle.listings[path], "too_large")
            text = ""
        page = await self.maker.create(parent, slug, name[:MAX_TITLE_CHARS], text, None, False)
        self._made(path, page, f"{path}/{INDEX}")

    def _made(self, path: str, page: Page, file: str) -> None:
        self.at[path] = page
        self.new[page.id] = page, file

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
        for page, file in self.new.values():
            content = await asyncio.to_thread(from_okf, page.content_md, file, targets)
            if len(content) <= MAX_CONTENT_CHARS:
                await self.maker.rewrite(page, content)

    async def _attach(self, files: dict[str, _File], bundle: Bundle) -> None:
        shown: dict[uuid.UUID, list[Page]] = {}
        for page, _ in self.new.values():
            for id_ in links.linked(page.content_md):
                shown.setdefault(id_, []).append(page)
        loose: uuid.UUID | None = None
        for path, file in files.items():
            on = shown.get(file.id, [])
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
