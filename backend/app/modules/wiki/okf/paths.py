"""Where a space's pages and files lie in its OKF bundle.

A page is `<its path>.md`, the pages below it lie in a folder of that name; the names are
the pages' own short ones (`slug`). `index.md` and `log.md` belong to the format in every
folder, so a page called so gets another name. Files lie under `_attachments/<path of
their page>/`."""

import unicodedata
import uuid
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Self

from app.modules.wiki.import_layout import ATTACHMENTS

NOTE = ".md"
RESERVED = frozenset({"index", "log"})


@dataclass(frozen=True, slots=True)
class PageRow:
    id: uuid.UUID
    parent_id: uuid.UUID | None
    slug: str
    title: str
    sort_order: int


@dataclass(frozen=True, slots=True)
class FileRow:
    id: uuid.UUID
    page_id: uuid.UUID
    filename: str


def key(path: str) -> str:
    """Names that differ only in case or Unicode form are one, as on many disks."""
    return unicodedata.normalize("NFC", path).casefold()


@dataclass
class Paths:
    pages: dict[uuid.UUID, PageRow] = field(default_factory=dict)
    page: dict[uuid.UUID, str] = field(default_factory=dict)  # without `.md`
    file: dict[uuid.UUID, str] = field(default_factory=dict)
    children: dict[uuid.UUID | None, list[uuid.UUID]] = field(
        default_factory=lambda: defaultdict(list)
    )
    titles: dict[str, uuid.UUID] = field(default_factory=dict)  # as `[[Title]]` finds them

    @classmethod
    def of(cls, pages: Iterable[PageRow], files: Iterable[FileRow]) -> Self:
        """A page below one that is not among them is left out with all below it."""
        found = cls()
        below: dict[uuid.UUID | None, list[PageRow]] = defaultdict(list)
        for row in pages:
            below[row.parent_id].append(row)
        found._place(below, None, "")
        taken: dict[str, int] = {}
        for file in files:
            if file.page_id in found.page:
                path = _free(f"{ATTACHMENTS}/{found.page[file.page_id]}/", file.filename, taken)
                found.file[file.id] = path
        return found

    def _place(
        self, below: dict[uuid.UUID | None, list[PageRow]], parent: uuid.UUID | None, folder: str
    ) -> None:
        rows = sorted(below.get(parent, []), key=lambda row: (row.sort_order, row.id))
        taken = {row.slug for row in rows} | RESERVED
        for row in rows:
            name, count = row.slug, 1
            if name in RESERVED:
                name = f"{row.slug}-page"
                while name in taken:
                    count += 1
                    name = f"{row.slug}-page-{count}"
                taken.add(name)
            self.pages[row.id] = row
            self.page[row.id] = folder + name
            self.children[parent].append(row.id)
            self.titles.setdefault(row.title.strip().lower(), row.id)
            self._place(below, row.id, f"{folder}{name}/")


def _free(folder: str, filename: str, taken: dict[str, int]) -> str:
    """A file's place: no hidden name, none of a concept, each once. `taken`: the paths given
    so far, with the last number tried for each."""
    name = f"_{filename}" if filename.startswith(".") else filename
    if name.lower().endswith(NOTE):
        name += ".txt"
    stem, dot, extension = name.rpartition(".")
    stem, extension = (stem, dot + extension) if stem else (name, "")
    first = path = folder + name
    count = taken.get(key(first), 1)
    while key(path) in taken:
        count += 1
        path = f"{folder}{stem} ({count}){extension}"
    taken[key(path)] = taken.get(key(path), 1)
    taken[key(first)] = count
    return path
