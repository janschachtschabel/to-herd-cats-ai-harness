"""Links in an OKF bundle: `[words](target)` alone, the target a path of the bundle from the
file's own folder or, with a `/` in front, from the root; percent-encoded. The app says
`/go/page/<id>`, `[[Title]]` and `/api/attachments/<id>`. What leads to nothing the other
side has stays as written, and so does code."""

import re
import unicodedata
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from posixpath import relpath
from urllib.parse import quote, unquote

from app.modules.wiki.models import MAX_CONTENT_CHARS
from app.modules.wiki.okf.paths import NOTE, Paths
from app.modules.wiki.vault import code
from app.modules.wiki.vault.links import EMBED, ESCAPE, LINK, SCHEME, WIKI, FileRef

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
_MARKS = re.compile(r"([\\\[\]|*_`<>])")
_TARGET = r"<[^<>\n]{1,1500}>|[^\s()<>]{1,1500}"
# `[name]: target`, a link's target said elsewhere; `[^name]:` is a footnote.
_DEFINED = re.compile(
    r"(?m)^( {0,3}\[(?!\^)[^\[\]\n]{1,999}\]:[ \t]+)(<[^<>\n]{1,1500}>|[^\s<>]{1,1500})"
)
_ENDS = re.compile(rf"((?<!\\)\]\()({_TARGET})")  # of any link: where it leads
_UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
_OURS = re.compile(rf"/(go/page|api/attachments)/({_UUID})(#[^\s()\"]{{0,500}})?")
_ALL = (WIKI, _ENDS, _DEFINED)


def heading_id(words: str) -> str:
    """The id the page view gives a heading (`headingId.ts`)."""
    return re.sub(r"[^a-z0-9]+", "-", words.lower().translate(_UMLAUTS)).strip("-")


def words(text: str) -> str:
    """Plain words as a link's label."""
    return _MARKS.sub(r"\\\1", " ".join(text.split()))


def address(path: str, folder: str) -> str:
    """The path of the bundle as a file in `folder` links it; a folder ends in `/`."""
    found = relpath(f"/{path}", f"/{folder}")
    return quote(found + "/" * path.endswith("/"), safe="/()!$&',;=@~+").translate(
        {ord("("): "%28", ord(")"): "%29"}
    )


def to_okf(markdown: str, at: str, paths: Paths) -> str:
    """The text of a page whose file is `at`. One that would no longer be taken in, for its
    length, keeps its `[[Title]]`, or every link as it is."""
    for patterns in (_ALL, _ALL[1:]):
        if len(text := _to_okf(markdown, at, paths, patterns)) <= MAX_CONTENT_CHARS:
            return text
    return markdown


def _to_okf(markdown: str, at: str, paths: Paths, patterns: tuple[re.Pattern[str], ...]) -> str:
    folder = at.rpartition("/")[0]

    def wiki(match: re.Match[str]) -> str:
        inner = ESCAPE.sub(r"\1", match[2])
        target, _, alias = inner.partition("|")
        title, _, part = target.partition("#")
        page = paths.titles.get(inner.strip().lower())
        if page is not None:
            alias, part = "", ""
        else:
            page = paths.titles.get(title.strip().lower())
        if page is None and (title.strip() or not part.strip()):
            return match[0]
        last = part.rpartition("#")[2].strip()
        anchor = f"#{quote(last if last.startswith('^') else heading_id(last))}" if last else ""
        label = alias.strip() or " > ".join(p.strip() for p in target.split("#") if p.strip())
        embedded = f' "{EMBED}"' if match[1] else ""
        path = address(paths.page[page] + NOTE, folder) if page is not None else ""
        return f"[{words(label)}]({path}{anchor}{embedded})"

    def ours(match: re.Match[str]) -> str:
        found = _OURS.fullmatch(match[2].strip("<>"))
        if found is None:
            return match[0]
        id_, page = uuid.UUID(found[2]), found[1] == "go/page"
        path = paths.page.get(id_) if page else paths.file.get(id_)
        if path is None:
            return match[0]
        return f"{match[1]}{address(path + NOTE * page, folder)}{found[3] or ''}"

    for pattern in patterns:
        markdown = code.replace(markdown, pattern, wiki if pattern is WIKI else ours)
    return markdown


@dataclass(frozen=True, slots=True)
class Targets:
    """What links can lead to, by path of the bundle: pages without `.md` (a folder is the
    page of its name), files whole."""

    pages: Mapping[str, uuid.UUID]
    files: Mapping[str, FileRef]


def resolved(target: str, folder: str) -> str | None:
    """The path of the bundle a target names, None for an address or one outside."""
    if not target or SCHEME.match(target) or target.startswith("//"):
        return None
    path = unicodedata.normalize("NFC", unquote(target))
    parts = [] if path.startswith("/") or not folder else folder.split("/")
    for part in path.split("/"):
        if part == "..":
            if not parts:
                return None
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return "/".join(parts)


def page_path(path: str) -> str:
    """The page a file or folder of the bundle is."""
    if path == f"index{NOTE}":
        return ""
    return path.removesuffix(f"/index{NOTE}").removesuffix(NOTE)


def from_okf(markdown: str, at: str, targets: Targets) -> str:
    """The text of the file `at` with its links as the app has them."""
    folder = at.rpartition("/")[0]

    def lead(target: str) -> tuple[str, FileRef | None] | None:
        written, hash_, part = target.strip("<>").partition("#")
        path = resolved(written, folder)
        if path is None:
            return None
        if (ref := targets.files.get(path)) is not None:
            return f"/api/attachments/{ref.id}{hash_}{part}", ref
        page = targets.pages.get(page_path(path))
        if page is None:
            return None
        part = unquote(part)
        anchor = quote(part) if part.startswith("^") else heading_id(part)
        return f"/go/page/{page}{'#' if anchor else ''}{anchor}", None

    def link(match: re.Match[str]) -> str:
        found = lead(match[3])
        if found is None:
            return match[0]
        new, ref = found
        shown = match[1] and ref is not None and ref.image
        title = EMBED if match[1] and not shown else match[4]
        said = f' "{title}"' if title else ""
        return f"{'!' if shown else ''}[{match[2]}]({new}{said})"

    def end(match: re.Match[str]) -> str:
        found = lead(match[2])
        return match[0] if found is None else match[1] + found[0]

    for pattern, new in ((LINK, link), (_ENDS, end), (_DEFINED, end)):
        markdown = code.replace(markdown, pattern, new)
    return markdown
