"""Whether a ZIP is an OKF bundle, where its root is, and what each entry is."""

import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field

from app.modules.wiki import archive
from app.modules.wiki.attachment_links import MANIFEST
from app.modules.wiki.models import MAX_DEPTH
from app.modules.wiki.okf.concept import read_concept
from app.modules.wiki.okf.index import LOCKED, PRODUCER
from app.modules.wiki.okf.paths import NOTE
from app.modules.wiki.vault import links, marker, notes
from app.modules.wiki.vault.entries import MAX_NOTE_BYTES

INDEX, LOG = f"index{NOTE}", f"log{NOTE}"


@dataclass
class Bundle:
    root: list[str] = field(default_factory=list)  # the folders above it in the archive
    own: bool = False  # written by the app: its listings say nothing of their own
    locked: frozenset[str] = frozenset()  # files closed to AI
    concepts: dict[str, zipfile.ZipInfo] = field(default_factory=dict)  # by path, no `.md`
    listings: dict[str, zipfile.ZipInfo] = field(default_factory=dict)  # by folder
    files: dict[str, zipfile.ZipInfo] = field(default_factory=dict)


def _hidden(parts: list[str]) -> bool:
    return parts[0] == "__MACOSX" or any(part.startswith(".") for part in parts)


def text_of(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> tuple[str, str | None]:
    """(the entry's text as far as it can be read, why it is no page's)."""
    try:
        raw = archive.read_entry(zipped, info, MAX_NOTE_BYTES)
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
    if any("/".join(parts) in (MANIFEST, marker.PATH) for _, parts in entries):
        return None
    shown = [(info, parts) for info, parts in entries if not _hidden(parts)]
    for info, parts in sorted(shown, key=lambda entry: len(entry[1])):
        if parts[-1] == INDEX and (front := _front(zipped, info)) and front.get("okf_version"):
            locked = front.get(LOCKED)
            paths = locked if isinstance(locked, list) else [locked]
            return Bundle(parts[:-1], PRODUCER in front, frozenset(map(str, paths)))
    if any(marker.CONFIG in parts for _, parts in entries):
        return None
    typed = 0
    for info, parts in shown:
        if not parts[-1].endswith(NOTE) or parts[-1] in (INDEX, LOG, f"README{NOTE}"):
            continue
        text, _ = text_of(zipped, info)
        if not read_concept(text, "").typed or links.has_wiki_links(text):
            return None
        typed += 1
    return Bundle() if typed else None


def _front(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> dict[object, object]:
    text = text_of(zipped, info)[0].removeprefix("\ufeff").replace("\r\n", "\n")
    return notes.mapping(notes.front_of(text)) or {}


def fill(
    bundle: Bundle, zipped: zipfile.ZipFile, skip: Callable[[zipfile.ZipInfo, str], None]
) -> None:
    """What each entry of the archive is; `skip` hears of what becomes nothing."""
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
        folder, name = "/".join(parts[depth:-1]), parts[-1]
        path = f"{folder}/{name}" if folder else name
        if name == LOG or path == INDEX:
            if path == INDEX:
                bundle.listings[""] = info
            if not bundle.own:
                skip(info, "reserved")
        elif len(parts) - depth > MAX_DEPTH and name.endswith(NOTE):
            skip(info, "too_deep")
        elif name == INDEX:
            bundle.listings[folder] = info
        elif name.endswith(NOTE) and name != NOTE:
            _add(bundle.concepts, path.removesuffix(NOTE), info, skip)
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
