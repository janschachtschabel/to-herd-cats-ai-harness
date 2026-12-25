"""Which entries of a ZIP are an Obsidian vault's notes and files, and whether it is one."""

import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field

from app.modules.wiki import archive, frontmatter
from app.modules.wiki.attachment_links import MANIFEST
from app.modules.wiki.models import MAX_CONTENT_CHARS, MAX_DEPTH
from app.modules.wiki.vault import links, marker, names

MAX_NOTE_BYTES = MAX_CONTENT_CHARS * 4 + 64 * 1024


@dataclass
class VaultEntries:
    """The archive's entries by path in the vault."""

    notes: dict[str, zipfile.ZipInfo] = field(default_factory=dict)
    files: dict[str, zipfile.ZipInfo] = field(default_factory=dict)
    about: marker.Marker = field(default_factory=marker.Marker)


def is_vault(zipped: zipfile.ZipFile) -> bool:
    """Whether the archive is an Obsidian vault: it holds the vault's settings, or its
    notes have names or links as only Obsidian writes them. An archive exported from the
    app as Markdown is none, though its pages may link so."""
    entries = [(info, archive.segments(info) or []) for info in zipped.infolist()]
    if any(marker.CONFIG in parts[:2] for _, parts in entries):
        return True
    if any("/".join(parts) == MANIFEST for _, parts in entries):
        return False
    for info, parts in entries:
        if info.is_dir() or not parts or _hidden(parts) or not names.is_note(parts[-1]):
            continue
        try:
            raw = archive.read_entry(zipped, info, MAX_NOTE_BYTES)
        except archive.UNREADABLE:
            continue
        text = (raw or b"").decode("utf-8", "replace")
        if {"title", "status"} <= frontmatter.parse(text)[0].keys():
            return False
        if any(" " in part for part in parts) or links.has_wiki_links(text):
            return True
    return False


def _hidden(parts: list[str]) -> bool:
    return parts[0] == "__MACOSX" or any(part.startswith(".") for part in parts)


def _wrapped(entries: list[list[str]]) -> bool:
    """Whether the vault's own folder was zipped, not what is in it."""
    entries = [parts for parts in entries if parts and parts[0] != "__MACOSX"]
    tops = {parts[0] for parts in entries if len(parts) > 1 or not parts[0].startswith(".")}
    return len(tops) == 1 and any(parts[1:2] == [marker.CONFIG] for parts in entries)


def entries_of(
    zipped: zipfile.ZipFile, skip: Callable[[zipfile.ZipInfo, str], None]
) -> VaultEntries:
    """The vault of the archive; `skip` hears of every entry left out."""
    found = VaultEntries()
    entries = [(info, archive.segments(info)) for info in zipped.infolist()]
    start = 1 if _wrapped([parts for _, parts in entries if parts]) else 0
    for info, parts in entries:
        if parts is None:
            skip(info, "unsafe_path")
            continue
        parts = parts[start:]
        if "/".join(parts) == marker.PATH:
            try:
                raw = archive.read_entry(zipped, info, marker.MAX_BYTES)
            except archive.UNREADABLE:
                raw = None
            found.about = marker.Marker.read(raw)
        if info.is_dir() or not parts or _hidden(parts):
            continue
        clean = names.parts("/".join(parts))
        if clean is None:
            skip(info, "unsafe_path")
            continue
        path = "/".join(clean)
        kind = found.notes if names.is_note(path) and len(clean[-1]) > 3 else found.files
        if kind is found.notes and len(clean) > MAX_DEPTH:
            skip(info, "too_deep")
        elif path in kind:
            skip(info, "duplicate")
        else:
            kind[path] = info
    return found
