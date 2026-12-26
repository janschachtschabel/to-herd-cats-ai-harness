"""Writing notes: a new or changed note, one that moved, one that is gone.

A note's folder is the page above it: missing ones are made empty, and empty ones that
lose their last page go to the trash. Exactly the file that moved or went is touched: the
pages below it stay where the vault has them, under an empty page in its place."""

import uuid

from app.core.access import Action, require
from app.core.errors import Conflict, Forbidden, ValidationFailed
from app.modules.tags.models import SubjectType
from app.modules.tags.service import TagService
from app.modules.wiki.ai_lock import AiLockService
from app.modules.wiki.models import (
    MAX_CONTENT_CHARS,
    MAX_PROPERTIES_CHARS,
    MAX_TITLE_CHARS,
    Page,
    PageStatus,
)
from app.modules.wiki.space_files import SpaceFiles
from app.modules.wiki.trash import PageTrash
from app.modules.wiki.vault import links, names, notes
from app.modules.wiki.vault.base import VaultWrites, clean_path, path_changed, path_taken
from app.modules.wiki.vault.tree import Entry, VaultTree
from app.modules.wiki.vault.tree_repository import PageRow
from app.modules.wiki.visibility import page_not_found

FOLD_SECONDS = 600  # saves of one sitting are one version


class NoteWrites(VaultWrites):
    async def put_note(
        self, path: str, text: str, page_id: uuid.UUID | None, version: int | None
    ) -> Entry:
        """The note at `path`: a new page (no `page_id`), or the text of one at the
        `version` the vault read."""
        folder, name = names.split(clean_path(path, note=True))
        stem = name[: -len(names.NOTE)]
        if "\x00" in text:
            raise ValidationFailed(code="vault.note_invalid")
        tree = await self.open()
        there = tree.page_at(names.join(folder, stem))
        if page_id is not None:
            self._note(tree, page_id, version)
            if there != page_id:
                raise path_changed()
        elif there is not None and not tree.is_folder(there):
            raise path_taken()
        page = await self._write(tree, folder, stem, text, there)
        await self._take_files(tree, page)
        return await self.entry(page.id)

    async def move_note(self, page_id: uuid.UUID, path: str, version: int) -> Entry:
        folder, name = names.split(clean_path(path, note=True))
        stem = name[: -len(names.NOTE)]
        tree = await self.open()
        self._note(tree, page_id, version)
        here, target = tree.path[page_id], tree.page_at(names.join(folder, stem))
        if target is not None and target != page_id:
            if not tree.is_folder(target) or target == tree.files_page:
                raise path_taken()
        if target != page_id:
            await self._leave_folder(tree, page_id)
            parent = await self._folder(await self.tree(), folder)
            if parent != tree.pages[page_id].parent_id:
                await self._place(page_id, parent)
            if target is not None:
                await self._merge(target, page_id)
        if names.leaf(here) != stem:
            page = await self.pages.readable(self.actor, page_id, lock=True)
            await self._save(page, title=stem[:MAX_TITLE_CHARS])
        await self._prune(tree, tree.pages[page_id].parent_id)
        return await self.entry(page_id)

    async def delete_note(self, page_id: uuid.UUID, version: int) -> None:
        """Into the trash; its files stay in the vault, on the page for loose files. Those
        of a draft would be seen there: they go where any trashed page's go (`trash.py`)."""
        await require(self.session, self.actor, Action.PAGE_TRASH, self.space_id)
        tree = await self.open()
        row = self._note(tree, page_id, version)
        if page_id == tree.files_page:  # the files on it are no part of the note
            await self._write(tree, *names.split(tree.path[page_id]), "", page_id)
            return
        await self._leave_folder(tree, page_id)
        files = await self.rows.files_on([page_id])
        if files and row.status == PageStatus.PUBLISHED:
            loose = await SpaceFiles(self.session).page(self.actor, self.space_id)
            await self.rows.hand_over(files, loose.id)
        await self.pages.trash(self.actor, page_id, version)
        await self._prune(tree, row.parent_id)

    # --- the text ------------------------------------------------------------------

    async def _write(
        self, tree: VaultTree, folder: str, stem: str, text: str, page_id: uuid.UUID | None
    ) -> Page:
        page = await self.pages.readable(self.actor, page_id, lock=True) if page_id else None
        note = notes.read_note(text, stem)
        has = await self.tags.of(page) if page else []
        wanted, unknown = await self.tags.wanted(note, has)
        # What the app cannot take over stays in the properties, as it was written.
        keep = {"tags"} if unknown else set[str]()
        if note.draft and page and page.status == PageStatus.PUBLISHED:
            keep.add("status")
        if note.title and names.stem_of(note.title) != names.stem_of(stem):
            # Numbered: the title counts only beside another note that has the name.
            beside = tree.page_at(names.join(folder, names.stem_of(note.title))) is not None
            if note.title != page.title if page else not beside:
                keep.add("title")
        note = notes.read_note(text, stem, keep=keep)
        properties = note.properties
        body = links.from_vault(note.body, tree.links, folder, tree.titles)
        if len(body) > MAX_CONTENT_CHARS or len(properties) > MAX_PROPERTIES_CHARS:
            raise ValidationFailed(code="vault.note_too_large")
        title = note.title if note.title and len(note.title) <= MAX_TITLE_CHARS else stem
        title = title[:MAX_TITLE_CHARS]
        if page is None:
            parent = await self._folder(tree, folder)
            page = await self._create(parent, title, body, note, properties)
            tree.add_page(page)
            await TagService(self.session).set_on_new_page(self.actor, page, wanted)
            return page
        if names.stem_of(page.title) != names.stem_of(stem):
            title = page.title  # numbered beside another page: the file name is not its own
        await self._save(page, title=title, content_md=body)
        await self.pages.set_properties(self.actor, page.id, properties, page.version)
        if set(wanted) != {tag.id for tag in has}:
            await TagService(self.session).set_for(
                self.actor, SubjectType.PAGE, page.id, wanted, version=page.version
            )
        if note.no_ai and not page.no_ai:
            await AiLockService(self.session).lock_page(self.actor, page)
        if page.status == PageStatus.DRAFT and not note.draft:
            try:
                await self.pages.publish(self.actor, page.id, page.version)
            except (Forbidden, Conflict):  # not hers to publish, or below a draft
                pass
        return page

    async def _create(
        self,
        parent: uuid.UUID | None,
        title: str,
        body: str = "",
        note: notes.Note | None = None,
        properties: str = "",
    ) -> Page:
        note = note or notes.Note()
        return await self.pages.create(
            self.actor,
            self.space_id,
            parent,
            title,
            body,
            source=self.source,
            session_key=self.session_key,
            siblings=self.siblings,
            publish=not note.draft,
            no_ai=note.no_ai,
            properties=properties,
        )

    async def _save(self, page: Page, *, title: str, content_md: str | None = None) -> None:
        await self.pages.update(
            self.actor,
            page.id,
            title=title,
            content_md=content_md,
            version=page.version,
            source=self.source,
            session_key=self.session_key,
            coalesce_seconds=FOLD_SECONDS,
        )

    async def _take_files(self, tree: VaultTree, page: Page) -> None:
        """Loose files a published note shows belong to it from now on, and those of the
        vault that a draft holds. A draft hides what it holds: it takes none, but locked for
        AI it locks the loose ones it shows."""
        if page.id == tree.files_page:
            return
        shown = [tree.files[id_] for id_ in links.linked(page.content_md) if id_ in tree.files]
        if page.status != PageStatus.PUBLISHED:
            if page.no_ai and (own := [f.id for f in shown if f.page_id == tree.files_page]):
                await self.rows.lock(own)
            return
        taken = [
            file.id
            for file in shown
            if file.page_id == tree.files_page
            or (
                file.vault_path is not None
                and file.page_id != page.id
                and tree.pages[file.page_id].status == PageStatus.DRAFT
            )
        ]
        if taken:
            await self.rows.hand_over(taken, page.id)

    # --- the tree ------------------------------------------------------------------

    def _note(self, tree: VaultTree, page_id: uuid.UUID, version: int | None) -> PageRow:
        page = tree.pages.get(page_id)
        if page is None:
            raise page_not_found()
        if page.version != version:
            raise Conflict(code="page.version_conflict", details={"current_version": page.version})
        return page

    async def _folder(self, tree: VaultTree, folder: str) -> uuid.UUID | None:
        """The page whose folder this is, made empty where there is none."""
        parent: uuid.UUID | None = None
        path = ""
        for part in folder.split("/") if folder else []:
            path = names.join(path, names.stem_of(part))
            there = tree.page_at(path)
            if there is None:
                page = await self._create(parent, part[:MAX_TITLE_CHARS])
                tree.add_page(page)
                there = page.id
            parent = there
        return parent

    async def _place(self, page_id: uuid.UUID, parent: uuid.UUID | None) -> None:
        page = await self.pages.readable(self.actor, page_id)
        await self.pages.move(
            self.actor, page_id, new_parent_id=parent, position=None, version=page.version
        )

    async def _leave_folder(self, tree: VaultTree, page_id: uuid.UUID) -> None:
        """The page's folder stays without it: an empty page takes the pages below."""
        if below := tree.children.get(page_id):
            title, page = names.leaf(tree.path[page_id]), tree.pages[page_id]
            # A draft's title is seen by those alone who see drafts, a locked one's by no AI.
            hidden = notes.Note(draft=page.status == PageStatus.DRAFT, no_ai=page.no_ai)
            folder = await self._create(page.parent_id, title[:MAX_TITLE_CHARS], note=hidden)
            for child in below:
                await self._place(child.id, folder.id)

    async def _merge(self, folder_id: uuid.UUID, page_id: uuid.UUID) -> None:
        """The page takes the place of the empty page that stood for its folder, with the
        pages below it and its files. A draft would hide the files: they become loose."""
        tree = await self.tree()
        for child in tree.children.get(folder_id, []):
            await self._place(child.id, page_id)
        if files := await self.rows.files_on([folder_id]):
            if tree.pages[page_id].status == PageStatus.PUBLISHED:
                await self.rows.hand_over(files, page_id)
            else:
                loose = await SpaceFiles(self.session).page(self.actor, self.space_id)
                await self.rows.hand_over(files, loose.id)
        folder = await self.pages.readable(self.actor, folder_id)
        await PageTrash(self.session).drop_empty(self.actor, folder)

    async def _prune(self, before: VaultTree, page_id: uuid.UUID | None) -> None:
        """Empty pages that stood for a folder go with the last page in it."""
        while page_id is not None and before.is_folder(page_id):
            now = await self.tree()
            holds = now.children.get(page_id) or any(
                file.page_id == page_id for file in now.files.values()
            )
            if holds or page_id not in now.pages or page_id == now.files_page:
                return
            folder = await self.pages.readable(self.actor, page_id)
            await PageTrash(self.session).drop_empty(self.actor, folder)
            page_id = before.pages[page_id].parent_id
