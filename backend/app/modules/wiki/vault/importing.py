"""Importing an Obsidian vault from a ZIP (`transfer.py` has checked the right, read and
scanned the archive).

Every note becomes the page at its path, every other file an attachment of the page the
marker of an exported vault names, else of the first note that links it, else of the page
for loose files; links, tags and properties as for a single note (`note_writes.py`).
What is there already stays as it is. Hidden folders (`.obsidian`, `.trash`) are no part
of a vault's content.

Files are stored first, outside any transaction; then everything is made in one, on a
tree read once. The import only ever locks for AI: a file is locked with a note that
shows it, by the marker, and in doubt when a note that is locked or unreadable is left out.
Nor does it show a draft's files to readers: with a draft left out they stay out too."""

import asyncio
import re
import uuid
import zipfile
from dataclasses import dataclass

from uuid_utils.compat import uuid7

from app.core.access import Action, require
from app.core.access_repository import remembered_facts
from app.core.errors import AppError, ValidationFailed
from app.core.storage import StorageUnavailable
from app.modules.wiki import archive, filetypes
from app.modules.wiki.attachments import AttachmentService, StoredAhead
from app.modules.wiki.import_files import Unreadable, entry_chunks
from app.modules.wiki.import_result import ImportResult
from app.modules.wiki.models import Page, PageStatus, VersionSource
from app.modules.wiki.siblings import Siblings
from app.modules.wiki.space_files import SpaceFiles
from app.modules.wiki.vault import links, marker, names, notes
from app.modules.wiki.vault.entries import MAX_NOTE_BYTES, VaultEntries, entries_of
from app.modules.wiki.vault.tree import VaultTree
from app.modules.wiki.vault.writing import VaultWriter

_DIGITS = re.compile(r"(\d+)")


@dataclass(frozen=True, slots=True)
class _File:
    info: zipfile.ZipInfo
    id: uuid.UUID
    stored: StoredAhead


def _stem(path: str, items: dict[str, zipfile.ZipInfo | None]) -> str:
    return path if items[path] is None else path[: -len(names.NOTE)]


def _titles(found: VaultEntries) -> dict[str, str]:
    """The titles the marker says, of names one note alone has in the archive by now."""
    count: dict[str, int] = {}
    for path in {names.key(p[: -len(names.NOTE)]) for p in found.notes}:
        count[names.leaf(path)] = count.get(names.leaf(path), 0) + 1
    return {name: title for name, title in found.about.titles.items() if count.get(name) == 1}


def _natural(path: str) -> list[tuple[bool, int, str]]:
    """`Kapitel 2` before `Kapitel 10`."""
    return [
        (not part.isdecimal(), int(part) if part.isdecimal() else 0, part)
        for part in _DIGITS.split(names.key(path))
    ]


class VaultImport(VaultWriter):
    async def run(self, zipped: zipfile.ZipFile) -> ImportResult:
        """The caller's transaction is committed."""
        self.result = ImportResult()
        self.source, self.siblings = VersionSource.IMPORT, Siblings()
        self.doubt = False  # a locked note is left out: whose files are they?
        self.homes: dict[str, uuid.UUID] = {}  # the page made of each path of the archive
        self.kept_out: dict[str, str] = {}  # drafts left out, with the reason
        found = await asyncio.to_thread(entries_of, zipped, self.result.skip)
        files = await self._store(zipped, found)
        await require(self.session, self.actor, Action.SPACE_MANAGE, self.space_id)
        with remembered_facts(self.session):
            tree = await self.open()
            for path in [path for path in files if tree.file_at(path) is not None]:
                self.result.skip(files.pop(path).info, "exists")  # come meanwhile
            tree.links = tree.links.also(
                {
                    path: links.FileRef(
                        file.id, names.leaf(path), filetypes.is_picture(file.stored.mime)
                    )
                    for path, file in files.items()
                }
            )
            tree.titles = _titles(found)
            pages = await self._notes(zipped, found, tree)
            await self._attach(files, pages, found.about)
        return self.result

    async def _store(self, zipped: zipfile.ZipFile, found: VaultEntries) -> dict[str, _File]:
        """The files that are new to the space, stored; a store that fails fails the
        import."""
        tree = await self.tree()
        attachments = AttachmentService(self.session)
        files: dict[str, _File] = {}
        taken: set[str] = set()
        for path, info in found.files.items():
            if tree.file_at(path) is not None or names.key(path) in taken:
                self.result.skip(info, "duplicate" if names.key(path) in taken else "exists")
                continue
            chunks = entry_chunks(zipped, info)
            try:
                stored = await attachments.store_ahead(self.actor, names.leaf(path), chunks)
            except Unreadable:
                self.result.skip(info, "unreadable")
            except StorageUnavailable:
                raise
            except AppError as error:
                self.result.skip(info, error.code.rpartition(".")[2])
            else:
                taken.add(names.key(path))
                files[path] = _File(info, uuid7(), stored)
        await self.session.commit()
        return files

    async def _notes(
        self, zipped: zipfile.ZipFile, found: VaultEntries, tree: VaultTree
    ) -> list[Page]:
        """A page for every note and folder, the upper ones first, siblings in the order
        the marker names, else by name."""
        rank = {path: at for at, path in enumerate(found.about.order)}
        items: dict[str, zipfile.ZipInfo | None] = {}
        for path, info in found.notes.items():
            folder = names.split(path)[0]
            while folder:
                items.setdefault(folder, None)
                folder = names.split(folder)[0]
            items[path] = info
        ordered = sorted(
            items,
            key=lambda path: (
                path.count("/"),
                rank.get(names.key(_stem(path, items)), len(rank)),
                items[path] is None,
                _natural(_stem(path, items)),  # "Notiz" before "Notiz 2"
            ),
        )
        pages: list[Page] = []
        written: set[uuid.UUID] = set()
        for path in ordered:
            entry = items[path]
            if entry is None:
                if (made := await self._folder(tree, path)) is not None:
                    self.homes[names.key(path)] = made
            elif (page := await self._page(zipped, entry, path, tree, written)) is not None:
                pages.append(page)
                written.add(page.id)
        return pages

    async def _page(
        self,
        zipped: zipfile.ZipFile,
        info: zipfile.ZipInfo,
        path: str,
        tree: VaultTree,
        written: set[uuid.UUID],
    ) -> Page | None:
        folder, name = names.split(path)
        stem = name[: -len(names.NOTE)]
        text, refused = await _text(zipped, info)
        unread = refused is not None and not text
        at = "/".join(map(names.stem_of, [*(folder.split("/") if folder else []), stem]))
        there = tree.page_at(at)
        if there is not None and (there in written or not tree.is_folder(there)):
            refused = "duplicate" if there in written else "exists"
        page = None
        if refused is None:
            try:
                page = await self._write(tree, folder, stem, text, there)
            except ValidationFailed as error:
                if error.code != "vault.note_too_large":
                    raise
                refused = "too_large"
        own = names.key(names.join(folder, stem))
        if page is None:
            self.result.skip(info, refused or "")
            left = notes.read_note(text, stem)
            self.doubt = self.doubt or unread or left.no_ai
            # Its files go to the page that is there, unless readers would see a draft's.
            hidden = unread or left.draft
            if there and (not hidden or tree.pages[there].status == PageStatus.DRAFT):
                self.homes[own] = there
            elif hidden:
                self.kept_out[own] = refused or ""
            return None
        self.homes[own] = page.id
        self.result.created += there is not None  # an empty folder's page became the note
        self.result.locked += there is not None and page.no_ai  # a new one: `_create`
        return page

    async def _create(
        self,
        parent: uuid.UUID | None,
        title: str,
        body: str = "",
        note: notes.Note | None = None,
        properties: str = "",
    ) -> Page:
        self.result.created += 1
        page = await super()._create(parent, title, body, note, properties)
        self.result.locked += page.no_ai  # its own lock, or that of the page above
        return page

    async def _attach(
        self, files: dict[str, _File], pages: list[Page], about: marker.Marker
    ) -> None:
        shown: dict[uuid.UUID, list[Page]] = {}
        for page in pages:
            for id_ in links.linked(page.content_md):
                shown.setdefault(id_, []).append(page)
        loose: uuid.UUID | None = None
        for path, file in files.items():
            on, named = shown.get(file.id, []), about.page_of(path)
            home = self.homes.get(named or "")
            if home is None and on and named != marker.LOOSE:
                # A draft would hide it from those who see it in another note.
                home = min(on, key=lambda p: p.status != PageStatus.PUBLISHED).id
            elif home is None and named in self.kept_out:
                self.result.skip(file.info, self.kept_out[named])
                continue
            elif home is None:
                if loose is None:
                    loose = (await SpaceFiles(self.session).page(self.actor, self.space_id)).id
                home = loose
            no_ai = about.locks(path) or any(p.no_ai for p in on) or (self.doubt and not on)
            await AttachmentService(self.session).add_stored(
                self.actor,
                home,
                file.stored,
                no_ai=no_ai,
                vault_path=path,
                attachment_id=file.id,
            )
            self.result.attachments += 1
            self.result.locked += no_ai


async def _text(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> tuple[str, str | None]:
    """(the note's text as far as it can be read, why it is left out)."""
    try:
        raw = await asyncio.to_thread(archive.read_entry, zipped, info, MAX_NOTE_BYTES)
    except archive.UNREADABLE:
        return "", "unreadable"
    if raw is None:
        return "", "too_large"
    text = raw.decode("utf-8", "replace")
    if "\x00" in text or text.encode() != raw:
        return text, "invalid_text"
    return text, None
