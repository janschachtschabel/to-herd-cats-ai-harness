"""Whether a ZIP is an OKF bundle, where its root is, and what each entry is."""

import re
import unicodedata
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field

from app.modules.wiki import archive
from app.modules.wiki.attachment_links import MANIFEST as MARKDOWN_EXPORT
from app.modules.wiki.models import MAX_DEPTH
from app.modules.wiki.okf.concept import LOCK, names_of, word_of
from app.modules.wiki.okf.index import LOCKED, MANIFEST, PRODUCER, read_manifest
from app.modules.wiki.okf.paths import NOTE, key
from app.modules.wiki.vault import links, marker, notes
from app.modules.wiki.vault.entries import MAX_NOTE_BYTES

MANIFEST_BYTES = 4 * 1024 * 1024
# The first lines of a page the app exported as Markdown (`export.page_markdown`).
_MARKDOWN = re.compile(r'---\ntitle: ".*"\nstatus: "(?:draft|published)"\ntags: \[')
_HEAD_BYTES = 256 * 1024  # of a listing, enough for its front matter
INDEX, LOG = f"index{NOTE}", f"log{NOTE}"


@dataclass
class Bundle:
    root: list[str] = field(default_factory=list)  # the folders above it in the archive
    own: bool = False  # written by the app: its listings say nothing of their own
    locking: bool = False  # it says that some of its files are closed to AI
    files_said: dict[str, bool] | None = None  # which: by `paths.key`, None when it is unknown
    concepts: dict[str, zipfile.ZipInfo] = field(default_factory=dict)  # by path, no `.md`
    listings: dict[str, zipfile.ZipInfo] = field(default_factory=dict)  # by folder
    files: dict[str, zipfile.ZipInfo] = field(default_factory=dict)
    twice: list[tuple[str, zipfile.ZipInfo]] = field(default_factory=list)  # concepts, again
    too_deep: dict[str, zipfile.ZipInfo] = field(default_factory=dict)  # concepts left out

    def locks(self, path: str) -> bool:
        """Whether a file is closed to AI, in doubt yes: one the bundle does not know."""
        if self.files_said is None:
            return self.locking
        return self.files_said.get(key(path), True)


def _hidden(parts: list[str]) -> bool:
    return parts[0] == "__MACOSX" or any(part.startswith(".") for part in parts)


def text_of(
    zipped: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int = MAX_NOTE_BYTES
) -> tuple[str, str | None]:
    """(the entry's text as far as it can be read, why it is no page's)."""
    try:
        raw = archive.read_entry(zipped, info, limit)
    except archive.UNREADABLE:
        return "", "unreadable"
    if raw is None:
        return "", "too_large"
    text = raw.decode("utf-8", "replace")
    return text, "invalid_text" if "\x00" in text or text.encode() != raw else None


def bundle_of(zipped: zipfile.ZipFile) -> Bundle | None:
    """The bundle whose root says its version; else an archive every Markdown file of which
    says its `type`, as only a bundle's do. A vault and an export as Markdown are none."""
    entries = [
        (info, parts)
        for info in zipped.infolist()
        if not info.is_dir() and (parts := archive.segments(info))
    ]
    if any("/".join(parts) in (MARKDOWN_EXPORT, marker.PATH) for _, parts in entries):
        return None
    shown = [(info, parts) for info, parts in entries if not _hidden(parts)]
    for info, parts in sorted(shown, key=lambda entry: len(entry[1])):
        if parts[-1] == INDEX and word_of(front := _head(zipped, info), "okf_version"):
            says, root = names_of(front), parts[:-1]
            return _said(Bundle(root, PRODUCER in says, LOCKED in says), zipped, shown)
    for _, parts in shown:
        if "/".join(parts[-2:]) == MANIFEST:  # one of ours that lost its root's listing
            return _said(Bundle(parts[:-2], own=True), zipped, shown)
    if any(marker.CONFIG in parts for _, parts in entries):
        return None
    typed = 0
    for info, parts in shown:
        if not parts[-1].endswith(NOTE) or parts[-1] in (INDEX, LOG, f"README{NOTE}"):
            continue
        text, _ = text_of(zipped, info)
        front = notes.front_of(text)
        if LOCK in names_of(front):
            return _said(Bundle(own=True), zipped, shown)
        if _MARKDOWN.match(text) or not word_of(front, "type") or links.has_wiki_links(text):
            return None
        typed += 1
    return _said(Bundle(), zipped, shown) if typed else None


def _said(
    bundle: Bundle, zipped: zipfile.ZipFile, entries: list[tuple[zipfile.ZipInfo, list[str]]]
) -> Bundle:
    """The bundle with what its manifest says of its files."""
    for info, parts in entries:
        if parts == [*bundle.root, *MANIFEST.split("/")]:
            text, refused = text_of(zipped, info, MANIFEST_BYTES)
            bundle.locking = True
            bundle.files_said = None if refused else read_manifest(text)
    return bundle


def _head(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> str:
    """The front matter of a listing, however long the listing is."""
    try:
        with zipped.open(info) as entry:
            return notes.front_of(entry.read(_HEAD_BYTES).decode("utf-8", "replace"))
    except archive.UNREADABLE:
        return ""


def fill(
    bundle: Bundle, zipped: zipfile.ZipFile, skip: Callable[[zipfile.ZipInfo, str], None]
) -> None:
    """What each entry of the archive is, by its path in one Unicode form, whatever packed
    it; `skip` hears of what becomes nothing."""
    depth = len(bundle.root)
    for info in zipped.infolist():
        parts = archive.segments(info)
        if parts is None:
            skip(info, "unsafe_path")
            continue
        if info.is_dir() or not parts or _hidden(parts):
            continue
        if parts[:depth] != bundle.root:
            skip(info, "outside_bundle")
            continue
        path = unicodedata.normalize("NFC", "/".join(parts[depth:]))
        folder, _, name = path.rpartition("/")
        if path == MANIFEST:
            continue
        if name == LOG or path == INDEX:
            if path == INDEX:
                bundle.listings[""] = info
            if not bundle.own or folder:
                skip(info, "reserved")
        elif len(parts) - depth > MAX_DEPTH and name.endswith(NOTE):
            skip(info, "too_deep")
            if name != INDEX:
                bundle.too_deep[path.removesuffix(NOTE)] = info
        elif name == INDEX:
            bundle.listings[folder] = info
        elif name.endswith(NOTE) and name != NOTE:
            if (path := path.removesuffix(NOTE)) in bundle.concepts:
                bundle.twice.append((path, info))
            _add(bundle.concepts, path, info, skip)
        else:
            _add(bundle.files, path, info, skip)


def _add(
    kind: dict[str, zipfile.ZipInfo],
    path: str,
    info: zipfile.ZipInfo,
    skip: Callable[[zipfile.ZipInfo, str], None],
) -> None:
    if path in kind:
        skip(info, "duplicate")
    else:
        kind[path] = info
