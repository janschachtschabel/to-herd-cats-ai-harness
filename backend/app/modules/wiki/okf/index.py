"""The files an OKF bundle reserves: `index.md`, what a folder holds and in which order,
and `log.md`, what changed when. Both are written anew with each export; of a bundle that
comes in, the listings say order and names. Beside them the app writes which files are
closed to AI, where one is."""

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from app.modules.wiki.okf.concept import quoted
from app.modules.wiki.okf.links import address, page_path, resolved, words
from app.modules.wiki.okf.paths import NOTE, key
from app.modules.wiki.vault import code
from app.modules.wiki.vault.links import ESCAPE, LABEL, LINK

VERSION = "0.3"
PRODUCER = "x-to-herd-cats-ai-version"
LOCKED = "x-to-herd-cats-ai-locked-files"  # some files are locked: `MANIFEST` says which
MANIFEST = "_attachments/to-herd-cats-ai.json"
_HEADED = re.compile(r"# (?:Pages|Subdirectories)$")
_ENTRY = re.compile(rf"\* {LABEL}\(([^\s()]+)\)")
_SAID = 160  # characters of a page's first words
_MARKUP = re.compile(r"!?\[\[?([^\[\]\n]*)\]?\](?:\([^()\n]*\))?|[*_`~]+|<[^<>\n]{0,200}>")
_NO_WORDS = re.compile(r"^\s*(?:#{1,6}\s|[|>]|[-*_=]{3,}\s*$|[`~]{3}|!\[|\[!)")


@dataclass(frozen=True, slots=True)
class Listed:
    title: str
    path: str  # without `.md`
    said: str = ""
    folder: bool = False  # other pages lie below it


def first_words(markdown: str) -> str:
    """The beginning of a text's first paragraph, as plain words."""
    where, position = code.Code(markdown), 0
    for line in markdown[:20_000].splitlines(keepends=True):
        start, position = position, position + len(line)
        if not line.strip() or _NO_WORDS.match(line) or where.holds(start):
            continue
        text = " ".join(_MARKUP.sub(lambda m: m[1] or "", line).split())
        if len(text) > _SAID:
            text = text[:_SAID].rpartition(" ")[0].rstrip(" ,;:") + " …"
        if text:
            return text
    return ""


def listing(folder: str, entries: Iterable[Listed]) -> str:
    """`index.md` of a folder (`""` the root), its pages in the order given."""
    entries = list(entries)
    lines = ["# Pages", ""]
    lines += [_entry(e.title, address(e.path + NOTE, folder), e.said) for e in entries]
    if below := [e for e in entries if e.folder]:
        lines += ["", "# Subdirectories", ""]
        lines += [_entry(e.title, address(f"{e.path}/", folder), "") for e in below]
    return "\n".join([*lines, ""])


def is_listing(text: str, folder: str) -> bool:
    """Whether a listing says nothing but what the app writes into one: entries that lead
    to pages of the bundle."""
    lines = [line for line in text.split("\n") if line.strip()]
    return all(
        _HEADED.match(line)
        or ((link := _ENTRY.match(line)) and resolved(_bare(link[2]), folder) is not None)
        for line in lines
    )


def root_listing(name: str, version: str, entries: Iterable[Listed], *, locked: bool) -> str:
    """The root's `index.md`, which alone has a front matter; `locked`: some files are
    closed to AI."""
    front = [f'okf_version: "{VERSION}"', f"title: {quoted(name)}"]
    front.append(f"{PRODUCER}: {quoted(version)}")
    if locked:
        front.append(f"{LOCKED}: {quoted(MANIFEST)}")
    return "\n".join(["---", *front, "---", "", listing("", entries)])


def manifest(files: Mapping[str, bool]) -> str:
    """`files`: every file of the bundle by path, whether it is closed to AI."""
    return json.dumps({"files": dict(sorted(files.items()))}, ensure_ascii=False, indent=1)


def read_manifest(text: str) -> dict[str, bool] | None:
    """The files by path, in doubt closed; None when the text is no manifest."""
    try:
        files = json.loads(text)["files"]
        return {key(path): locked is not False for path, locked in files.items()}
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return None


def log(changes: Iterable[tuple[date, bool, str, str]]) -> str:
    """`changes`: (day, whether the page began then, its title, its path without `.md`),
    the newest first; a page is named once a day."""
    lines, day = ["# Directory Update Log"], None
    for on, new, title, path in changes:
        if on != day:
            lines += ["", f"## {on.isoformat()}", ""]
            day = on
        kind = "Creation" if new else "Update"
        lines.append(f"* **{kind}**: [{words(title)}]({address(path + NOTE, '')})")
    return "\n".join([*lines, ""])


def _entry(title: str, target: str, said: str) -> str:
    return f"* [{words(title)}]({target})" + (f" - {words(said)}" if said else "")


def listed_in(text: str, folder: str) -> list[tuple[str, str]]:
    """(path of a page, its name there) in the order a listing links them; the path may
    lead to nothing."""
    where, found = code.Code(text), dict[str, str]()
    for match in LINK.finditer(text):
        path = None if where.holds(match.start()) else resolved(_bare(match[3]), folder)
        if path and (page := page_path(path)):
            found.setdefault(page, " ".join(ESCAPE.sub(r"\1", match[2]).split()))
    return list(found.items())


def _bare(target: str) -> str:
    return target.strip("<>").partition("#")[0]
