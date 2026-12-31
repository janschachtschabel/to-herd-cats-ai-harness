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

_FORBIDDEN = re.compile(r'[\x00-\x1f\x7f-\x9f\ufeff\\/:*?"<>|#^\[\]\s]+')
_DIGITS = re.compile(r"(\d+)")
_CONTROL = re.compile(r"[\x00-\x1f\x7f\\]")
_REFUSED = re.compile(r'[:*?"<>|]+')  # by Windows and Android, in any name
_RESERVED = re.compile(r"(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?")


def _cut(text: str, limit: int) -> str:
    return text.encode()[:limit].decode(errors="ignore")


def stem_of(title: str) -> str:
    """The file name (without `.md`) of a page titled `title`; a stem is its own."""
    text = _FORBIDDEN.sub(" ", unicodedata.normalize("NFC", title)).strip(" .")
    text = _cut(text, MAX_STEM_BYTES).strip(" .") or FALLBACK
    return f"{text}_" if _RESERVED.fullmatch(text) else text


def _numbered_stem(stem: str, count: int | str) -> str:
    """`Plan` → `Plan 2`, never longer than `stem_of` leaves a name."""
    return f"{_cut(stem, MAX_STEM_BYTES - len(f' {count}')).rstrip(' .')} {count}"


def titled(stem: str, title: str) -> bool:
    """Whether the file `<stem>.md` may be the note of a page titled `title`: named so,
    or numbered beside another page of that title."""
    own, name = stem_of(title), stem_of(stem)
    number = re.search(r" ([1-9]\d{0,3})$", name)
    return name == own or (number is not None and name == _numbered_stem(own, number[1]))


def file_name(filename: str) -> str:
    """An attachment's name as a vault takes it, its extension kept."""
    stem, dot, extension = filename.rpartition(".")
    return f"{stem_of(stem)}.{stem_of(extension)}" if dot and stem else stem_of(filename)


def _fitting(part: str) -> str:
    if not _REFUSED.search(part) and part == part.rstrip(" .") and not _RESERVED.fullmatch(part):
        return part
    name = _REFUSED.sub(" ", part).strip(" ").rstrip(" .")
    stem, dot, extension = name.rpartition(".")
    name = f"{stem.rstrip(' ')}{dot}{extension}"
    if _RESERVED.fullmatch(name):
        base, dot, rest = name.partition(".")
        return f"{base}_{dot}{rest}"
    return f"_{name}" if not name or name.startswith(".") else name


def fitting(path: str) -> str:
    """The path of a vault's file as every system can write it: a Mac's `Was ist das?.png`
    is `Was ist das.png`. One that fits stays. The plugin reckons it too
    (`frontend/obsidian/paths.ts`)."""
    return "/".join(map(_fitting, path.split("/")))


def key(path: str) -> str:
    """What two paths share when a file system may take them for the same. The plugin
    reckons it too (`frontend/obsidian/paths.ts`): lower case, never `casefold`, which
    JavaScript does not have and for which `Maße` is `Masse`."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", path).lower())


def natural(folded: str) -> list[tuple[bool, int, str, str]]:
    """What sorts `kapitel 2` before `kapitel 10`, however many digits a number has."""
    return [
        (False, len(part.lstrip("0")), part.lstrip("0"), part)
        if part.isdecimal()
        else (True, 0, part, "")
        for part in _DIGITS.split(folded)
    ]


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
        candidate = _numbered_stem(name, count) if note else numbered(name, count)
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
