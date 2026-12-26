"""A space seen as an Obsidian vault (spec 2026-12-25-obsidian).

A page is `<title>.md`, the pages below it lie in the folder `<title>/`. Siblings whose
names a file system takes for one are numbered in the order they were made. A page that
holds nothing but other pages, and the empty page for loose files, are no note: in the
vault only the folder shows. A file lies where the vault put it, one from the app under
`_attachments/<page>/`."""

import hashlib
import re
import uuid
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import cached_property
from typing import Literal, Self

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.tags.models import SubjectType
from app.modules.tags.repository import tag_repository
from app.modules.wiki import filetypes
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.vault import names, notes
from app.modules.wiki.vault.links import FileRef, Files, from_vault, to_vault
from app.modules.wiki.vault.tree_repository import FileRow, PageRow, VaultRepository
from app.modules.wiki.visibility import PageReader

ATTACHMENTS = "_attachments"


@dataclass(frozen=True, slots=True)
class Entry:
    kind: Literal["note", "file"]
    id: uuid.UUID
    path: str
    version: int
    size: int | None = None  # a file's
    sha256: str | None = None


class VaultTree:
    """The vault as its reader sees it; paths of pages stand here without `.md`."""

    def __init__(
        self, session: AsyncSession, actor: Actor, pages: list[PageRow], files: list[FileRow]
    ) -> None:
        self.session, self.actor = session, actor
        self.pages = {page.id: page for page in pages}
        self.children: dict[uuid.UUID | None, list[PageRow]] = defaultdict(list)
        for page in pages:
            self.children[page.parent_id].append(page)
        self.files_page: uuid.UUID | None = None
        self.path: dict[uuid.UUID, str] = {}
        self._page_at: dict[str, uuid.UUID] = {}
        self._place(None, "")
        self.files = {file.id: file for file in files}
        self.file_path: dict[uuid.UUID, str] = {}
        self._file_at: dict[str, uuid.UUID] = {}
        self._stored_at: dict[str, uuid.UUID] = {}
        self._place_files(files)
        self.links = Files(
            {path: self._ref(id_, path) for id_, path in self.file_path.items()},
            {path: self._ref(id_, path) for path, id_ in self._stored_at.items()},
        )

    @classmethod
    async def load(cls, session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> Self:
        """The caller has checked that the actor reads the space."""
        rows = VaultRepository(session, actor, space_id)
        tree = cls(session, actor, await rows.pages(), await rows.files())
        tree.files_page = await rows.files_page()
        return tree

    def _ref(self, id_: uuid.UUID, path: str) -> FileRef:
        return FileRef(id_, names.leaf(path), filetypes.is_picture(self.files[id_].mime))

    def _place(self, parent: uuid.UUID | None, folder: str) -> None:
        todo = [(parent, folder)]
        while todo:
            parent, folder = todo.pop()
            for page in self.children.get(parent, []):
                path = self._name(page.id, page.title, folder)
                if page.id in self.children:
                    todo.append((page.id, path))

    def _name(self, page_id: uuid.UUID, title: str, folder: str) -> str:
        stem = names.free(names.stem_of(title), self._page_at, folder, note=True)
        path = names.join(folder, stem)
        self.path[page_id] = path
        self._page_at[names.key(path + names.NOTE)] = page_id
        return path

    def add_page(self, page: Page) -> None:
        """A page just made in this vault, where the notes after it find it."""
        filled = bool(page.content_md or page.properties)
        status = PageStatus(page.status)
        row = PageRow(
            page.id,
            page.parent_id,
            page.title,
            status,
            page.no_ai,
            page.version,
            page.sort_order,
            filled,
        )
        self.pages[page.id] = row
        self.children[page.parent_id].append(row)
        self._name(page.id, page.title, self.path[page.parent_id] if page.parent_id else "")

    def _place_files(self, files: list[FileRow]) -> None:
        # Those with a place of their own first: a file from the app gives way.
        for file in sorted(files, key=lambda f: (f.vault_path is None, f.id)):
            if file.vault_path is not None:
                folder, name = names.split(names.fitting(file.vault_path))
            else:
                folder = names.join(ATTACHMENTS, self.path.get(file.page_id, ""))
                name = names.file_name(file.filename)
            if names.is_note(name):
                name += ".txt"  # else the vault takes it for a page
            name = names.free(name, self._file_at, folder)
            path = names.join(folder, name)
            self.file_path[file.id] = path
            self._file_at[names.key(path)] = file.id
            if file.vault_path is not None and file.vault_path != path:
                self._stored_at.setdefault(names.key(file.vault_path), file.id)

    # --- asking --------------------------------------------------------------------

    def page_at(self, path: str) -> uuid.UUID | None:
        return self._page_at.get(names.key(path + names.NOTE))

    def file_at(self, path: str) -> uuid.UUID | None:
        """By its path here, else by the one it came with (`names.fitting`)."""
        at = names.key(path)
        return self._file_at.get(at) or self._stored_at.get(at)

    def is_folder(self, page_id: uuid.UUID) -> bool:
        """Whether the page is no note, only the folder of others."""
        page = self.pages[page_id]
        if page.filled or page_id == self.files_page:
            return not page.filled
        plain = page.status == PageStatus.PUBLISHED and not page.no_ai
        return plain and names.leaf(self.path[page_id]) == page.title and page_id in self.children

    def entry(self, id_: uuid.UUID) -> Entry:
        if (file := self.files.get(id_)) is not None:
            return Entry("file", id_, self.file_path[id_], file.version, file.size, file.sha256)
        return Entry("note", id_, self.path[id_] + names.NOTE, self.pages[id_].version)

    def entries(self) -> list[Entry]:
        """Notes, then files, each by path: a note's folders come before what is in them."""
        found = [self.entry(id_) for id_ in self.path if not self.is_folder(id_)]
        found += [self.entry(id_) for id_ in self.files]
        return sorted(found, key=lambda e: (e.kind == "file", e.path))

    def order(self) -> list[str]:
        """The paths of all pages, siblings in the order the app shows them."""
        found: list[str] = []
        for pages in self.children.values():
            pages = sorted(pages, key=lambda page: (page.sort_order, page.id))
            found += [self.path[page.id] for page in pages if page.id in self.path]
        return found

    def state(self) -> str:
        """The same as long as `entries` are."""
        digest = hashlib.sha256()
        for entry in self.entries():
            digest.update(f"{entry.id}\0{entry.version}\0{entry.path}\0".encode())
        return digest.hexdigest()

    # --- notes ---------------------------------------------------------------------

    async def note(self, page_id: uuid.UUID) -> str:
        """The page's note as the vault gets it; 404 for a page the actor does not see."""
        page = await PageReader(self.session).readable(self.actor, page_id)
        tags = await tag_repository(self.session, self.actor).tags_for(SubjectType.PAGE, [page_id])
        return self.render(page, [tag.name for tag in tags[page_id]])

    def same(self, page_id: uuid.UUID, mine: str, theirs: str) -> bool:
        """Whether `mine`, written down, would leave the page as its note `theirs` says it.
        A lock only the page has does not count: no text takes one away."""
        folder, stem = names.split(self.path[page_id])

        def said(text: str) -> notes.Note:
            note = notes.read_note(text, stem)
            body = from_vault(note.body, self.links, folder, self.titles)
            return notes.said(note, to_vault(body, self.links, self._renamed, self._note_names))

        one, other = said(mine), said(theirs)
        return replace(one, no_ai=one.no_ai or other.no_ai) == other

    def render(self, page: Page, tags: list[str], *, locked: bool = False) -> str:
        """`page` is of this tree; `locked`: its whole space is closed to AI."""
        stem = names.leaf(self.path[page.id])
        inline = {tag.lower() for tag in notes.inline_tags(page.content_md)}
        spelled = [tag for tag in map(notes.vault_tag, tags) if tag]
        shown = page.title != stem and names.titled(stem, page.title)
        return notes.write_note(
            notes.Note(
                title=page.title if shown else None,
                draft=page.status == PageStatus.DRAFT,
                no_ai=page.no_ai or locked,
                tags=[tag for tag in dict.fromkeys(spelled) if tag.lower() not in inline],
                properties=page.properties,
                body=to_vault(page.content_md, self.links, self._renamed, self._note_names),
            )
        )

    @cached_property
    def _note_names(self) -> dict[uuid.UUID, str]:
        """The shortest name that finds each page's note."""
        count: dict[str, int] = defaultdict(int)
        for path in self.path.values():
            count[names.key(names.leaf(path))] += 1
        leaves = {id_: names.leaf(path) for id_, path in self.path.items()}
        return {
            id_: leaf if count[names.key(leaf)] == 1 else self.path[id_]
            for id_, leaf in leaves.items()
        }

    @cached_property
    def _renamed(self) -> dict[str, str]:
        """Titles whose note has another name, unless several pages share the title."""
        count: dict[str, int] = defaultdict(int)
        for page in self.pages.values():
            count[names.key(page.title.strip())] += 1
        found = {}
        for id_, path in self.path.items():
            title, stem = self.pages[id_].title.strip(), names.leaf(path)
            if title != stem and count[names.key(title)] == 1:
                found[names.key(title)] = stem
        return found

    @cached_property
    def titles(self) -> dict[str, str]:
        """The way back from `_renamed`: the title of the page by its note's name, where
        one note alone has the name and a link can hold the title."""
        leaves: dict[str, list[str]] = defaultdict(list)
        for id_, path in self.path.items():
            leaves[names.key(names.leaf(path))].append(self.pages[id_].title.strip())
        return {
            leaf: titles[0]
            for leaf, titles in leaves.items()
            if len(titles) == 1
            and names.key(titles[0]) in self._renamed
            and not re.search(r"[|#^\[\]\\\n]", titles[0])
        }
