"""What a bundle's files say (`okf/importing.py`), read before anything is written: each
front matter once, and of a text that is refused only what still counts, its lock and
whether it is a draft."""

import zipfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

from app.modules.wiki.models import MAX_CONTENT_CHARS, MAX_PROPERTIES_CHARS
from app.modules.wiki.okf.bundle import INDEX, Bundle, text_of
from app.modules.wiki.okf.concept import Concept, read_concept, word_of
from app.modules.wiki.okf.index import is_listing, listed_in
from app.modules.wiki.okf.paths import NOTE, key
from app.modules.wiki.vault import names, notes

LISTING = INDEX.removesuffix(NOTE)


@dataclass(frozen=True, slots=True)
class Read:
    """A concept's file, read before anything is written; its body is read again then."""

    concept: Concept
    refused: str | None
    unread: bool  # nothing of its text is known
    titled: bool = False  # its front matter names it


def read_all(
    zipped: zipfile.ZipFile, bundle: Bundle, listings: Mapping[str, str]
) -> dict[str, Read]:
    """`listings`: what the folders without a concept say of themselves, by their file."""
    files = bundle.concepts | bundle.too_deep
    files |= {file: bundle.listings[folder] for file, folder in listings.items()}
    found = {path: _read_one(zipped, path, info) for path, info in files.items()}
    for path, info in bundle.twice:
        again = _read_one(zipped, path, info)
        if again.unread or again.concept.no_ai:
            locked = replace(found[path].concept, no_ai=True)
            found[path] = replace(found[path], concept=locked)
    return found


def _read_one(zipped: zipfile.ZipFile, path: str, info: zipfile.ZipInfo) -> Read:
    text, refused = text_of(zipped, info)
    concept = read_concept(text, path.rpartition("/")[2])
    if refused := refused or _refused(concept):
        left = Concept("", draft=concept.draft, no_ai=concept.no_ai)  # all that still counts
        return Read(left, refused, not text)
    titled = bool(word_of(notes.front_of(text), "title"))
    return Read(replace(concept, body=""), None, False, titled)


@dataclass
class Listings:
    """What the `index.md` files say of each page: its place and its name."""

    rank: dict[str, int] = field(default_factory=dict)
    name: dict[str, str] = field(default_factory=dict)
    ours: set[str] = field(default_factory=set)  # those that say nothing of their own

    @classmethod
    def read(cls, zipped: zipfile.ZipFile, bundle: Bundle) -> "Listings":
        found = cls()
        for folder, info in bundle.listings.items():
            text, refused = text_of(zipped, info)
            if refused is None:
                text = notes.split(text)[1]
                if bundle.own and is_listing(text, folder):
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


def folders_of(paths: Iterable[str]) -> set[str]:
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
