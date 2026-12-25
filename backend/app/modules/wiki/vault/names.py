"""File names of a vault: what a page's title becomes, and which paths are a vault's.

A title loses the characters a file system or an Obsidian link does not take; names that
differ only in case or Unicode form are one name (Windows and macOS keep one file)."""

import re
import unicodedata
from collections.abc import Container

from app.modules.wiki.models import MAX_VAULT_PATH_CHARS

NOTE = ".md"
MAX_STEM_BYTES = 200
FALLBACK = "Seite"

_FORBIDDEN = re.compile(r'[\x00-\x1f\x7f\\/:*?"<>|#^\[\]\s]+')
_CONTROL = re.compile(r"[\x00-\x1f\x7f\\]")
_RESERVED = re.compile(r"(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?")


def _cut(text: str, limit: int) -> str:
    return text.encode()[:limit].decode(errors="ignore")


def stem_of(title: str) -> str:
    """The file name (without `.md`) of a page titled `title`; a stem is its own."""
    text = _FORBIDDEN.sub(" ", unicodedata.normalize("NFC", title)).strip(" .")
    text = _cut(text, MAX_STEM_BYTES).strip(" .") or FALLBACK
    return f"{text}_" if _RESERVED.fullmatch(text) else text


def titled(stem: str, title: str) -> bool:
    """Whether the file `<stem>.md` may be the note of a page titled `title`: named so,
    or numbered beside another page of that title."""
    own, name = stem_of(title), stem_of(stem)
    return name == own or re.fullmatch(re.escape(own) + r" [1-9]\d{0,3}", name) is not None


def file_name(filename: str) -> str:
    """An attachment's name as a vault takes it, its extension kept."""
    stem, dot, extension = filename.rpartition(".")
    return f"{stem_of(stem)}.{stem_of(extension)}" if dot and stem else stem_of(filename)


def key(path: str) -> str:
    """What two paths share when a file system may take them for the same. The plugin
    reckons it too (`frontend/obsidian/paths.ts`): lower case, never `casefold`, which
    JavaScript does not have and for which `Maße` is `Masse`."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", path).lower())


def join(folder: str, name: str) -> str:
    return f"{folder}/{name}" if folder and name else folder or name


def split(path: str) -> tuple[str, str]:
    """(the folder, the name)."""
    folder, _, name = path.rpartition("/")
    return folder, name


def leaf(path: str) -> str:
    return path.rpartition("/")[2]


def is_note(path: str) -> bool:
    return path.lower().endswith(NOTE)


def numbered(name: str, count: int) -> str:
    """`Bild.png` → `Bild 2.png`; a note's stem has no extension to keep apart."""
    stem, dot, extension = name.rpartition(".")
    return f"{stem} {count}.{extension}" if dot and stem else f"{name} {count}"


def free(name: str, taken: Container[str], folder: str = "", *, note: bool = False) -> str:
    """`name`, or the first `name 2`, `name 3` … not in `taken` (keys of paths)."""
    prefix = f"{folder}/" if folder else ""
    suffix = NOTE if note else ""
    candidate, count = name, 1
    while key(f"{prefix}{candidate}{suffix}") in taken:
        count += 1
        candidate = f"{name} {count}" if note else numbered(name, count)
    return candidate


def parts(path: str) -> list[str] | None:
    """The folders and the name of a vault path, or None for one that is no file of the
    vault: absolute, leaving it, hidden (`.obsidian`, `.trash`), too long."""
    if not path or len(path) > MAX_VAULT_PATH_CHARS or _CONTROL.search(path):
        return None
    split = unicodedata.normalize("NFC", path).split("/")
    if any(not part.strip() or part.startswith(".") for part in split):
        return None
    return split
