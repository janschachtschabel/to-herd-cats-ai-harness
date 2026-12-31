"""Links to files, as a vault writes them and as the app does.

In a page a file is `/api/attachments/<id>`, so that page view and live editor show it; in
the vault it is `![[Bild.png|300]]`. A file that is embedded but no picture the app shows
keeps that in the link's title: `[a.pdf](/api/attachments/<id> "embed")`. What names no
file of the vault, or stands in code, stays as written."""

import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self
from urllib.parse import quote, unquote

from app.modules.wiki.vault import code
from app.modules.wiki.vault.names import key

EMBED = "embed"
_UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
LABEL = r"\[((?:[^\[\]\\\n]|\\.){0,1000})\]"
WIKI = re.compile(r"(?<!\\)(!?)\[\[([^\[\]\n]{1,1500})\]\]")
LINK = re.compile(
    rf"(?<!\\)(!?){LABEL}\((<[^<>\n]{{1,1500}}>|[^\s()<>]{{1,1500}})(?: \"([^\"\n]{{0,500}})\")?\)"
)
OURS = re.compile(
    rf"(?<!\\)(!?){LABEL}\(/api/attachments/({_UUID})(#[^\s()\"]{{0,200}})?"
    r"(?: \"([^\"\n]{0,500})\")?\)"
)
PAGE = re.compile(
    rf"(?<!\\)(?<!!){LABEL}\(/go/page/({_UUID})(#[^\s()\"]{{1,500}})?(?: \"([^\"\n]{{0,500}})\")?\)"
)
ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")
SCHEME = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*:")
PIPE = re.compile(r"\\?\|")


@dataclass(frozen=True, slots=True)
class FileRef:
    id: uuid.UUID
    name: str
    image: bool  # shown in the page


class Files:
    """The files of a vault by path, found as Obsidian finds them; `before`: also by the
    paths they had where they came from, whose names not every system takes."""

    def __init__(
        self, paths: Mapping[str, FileRef], before: Mapping[str, FileRef] | None = None
    ) -> None:
        self._paths = paths
        self._before: Files | None = Files(before) if before else None
        self._by_path = {key(path): ref for path, ref in paths.items()}
        self._by_name: dict[str, list[str]] = {}
        for path in sorted(paths, key=lambda p: (p.count("/"), p)):  # the nearest to the top
            self._by_name.setdefault(key(path.rpartition("/")[2]), []).append(path)
        self._path_of = {ref.id: path for path, ref in paths.items()}

    def also(self, paths: Mapping[str, FileRef]) -> Self:
        found = type(self)({**self._paths, **paths})
        found._before = self._before
        return found

    def spelled(self, file_id: uuid.UUID) -> tuple[str, str] | None:
        """(the shortest name that finds the file, its path)."""
        path = self._path_of.get(file_id)
        if path is None:
            return None
        name = path.rpartition("/")[2]
        return (name if len(self._by_name[key(name)]) == 1 else path), path

    def find(self, target: str, folder: str) -> FileRef | None:
        target = target.strip().removeprefix("/")
        for path in (_joined(folder, target), target):
            if path and (ref := self._by_path.get(key(path))):
                return ref
        named = self._by_name.get(key(target.rpartition("/")[2]), [])
        tail = key("/" + target.lstrip("./"))
        fitting = [path for path in named if key("/" + path).endswith(tail)]
        if fitting:
            return self._by_path[key(fitting[0])]
        return self._before.find(target, folder) if self._before else None


def from_vault(
    markdown: str, files: Files, folder: str, titles: Mapping[str, str] | None = None
) -> str:
    """The text of a note in `folder` with its files linked as the app links them;
    `titles`: of pages whose file has another name, by that name (`names.key`)."""

    def wiki(match: re.Match[str]) -> str:
        target, *rest = PIPE.split(match[2])
        path, hash_, part = target.partition("#")
        ref = files.find(path, folder) if "." in path else None
        if ref is None:
            title = (titles or {}).get(key(path.strip()))
            if title is None:
                return match[0]
            alias = "|".join(rest)
            alias = "" if alias == title else alias
            return f"{match[1]}{_wiki(match, title + hash_ + part, alias)}"
        label = "|".join(rest) or ref.name
        fragment = quote(f"{hash_}{part}", safe="#=&") if part else ""
        return _ours(bool(match[1]), label, ref, fragment)

    def link(match: re.Match[str]) -> str:
        target = match[3].strip("<>")
        if target.startswith(("/api/", "#")) or SCHEME.match(target):
            return match[0]
        path, hash_, part = target.partition("#")
        ref = files.find(unquote(path), folder) if "." in path else None
        if ref is None:
            return match[0]
        return _ours(bool(match[1]), match[2], ref, f"{hash_}{part}", match[4] or "")

    return code.replace(code.replace(markdown, LINK, link), WIKI, wiki)


def _ours(embedded: bool, label: str, ref: FileRef, fragment: str, title: str = "") -> str:
    shown = embedded and ref.image
    title = EMBED if embedded and not shown else title
    title = f' "{title}"' if title else ""
    return f"{'!' if shown else ''}[{label}](/api/attachments/{ref.id}{fragment}{title})"


def to_vault(
    markdown: str,
    files: Files,
    renamed: Mapping[str, str] | None = None,
    pages: Mapping[uuid.UUID, str] | None = None,
) -> str:
    """The text of a page as the vault's note; `renamed`: titles (by `names.key`) of pages
    whose file has another name; `pages`: the name that finds each page's note, for the
    links the visual editor writes (`/go/page/<id>`)."""

    def ours(match: re.Match[str]) -> str:
        found = files.spelled(uuid.UUID(match[3]))
        if found is None:
            return match[0]
        name, path = found
        embedded = "!" if match[1] or match[5] == EMBED else ""
        fragment = match[4] or ""
        label = ESCAPE.sub(r"\1", match[2])
        title = f' "{match[5]}"' if match[5] and match[5] != EMBED else ""
        if title or re.search(r"[\[\]]", label):  # what `[[…]]` cannot say
            return f"{embedded}[{match[2]}]({quote(path)}{fragment}{title})"
        alias = "" if label == path.rpartition("/")[2] else label
        return f"{embedded}{_wiki(match, name + unquote(fragment), alias)}"

    def by_id(match: re.Match[str]) -> str:
        name = (pages or {}).get(uuid.UUID(match[2]))
        if name is None:
            return match[0]
        label, part = ESCAPE.sub(r"\1", match[1]), match[3] or ""
        embedded = "!" if match[4] == EMBED else ""
        if re.search(r"[\[\]]", label):
            return f"{embedded}[{match[1]}]({quote(name)}.md{part})"
        target = name + unquote(part)
        return f"{embedded}{_wiki(match, target, '' if label == target else label)}"

    def by_title(match: re.Match[str]) -> str:
        # Escapes are the live editor's: inside `[[…]]` Obsidian reads them as written.
        target, *rest = (ESCAPE.sub(r"\1", part) for part in PIPE.split(match[2]))
        title, hash_, part = target.partition("#")
        stem = (renamed or {}).get(key(title.strip()))
        if stem is None:
            return f"{match[1]}{_wiki(match, target, '|'.join(rest))}"
        return f"{match[1]}{_wiki(match, stem + hash_ + part, '|'.join(rest) or title.strip())}"

    markdown = code.replace(markdown, WIKI, by_title)
    if pages:
        markdown = code.replace(markdown, PAGE, by_id)
    return code.replace(markdown, OURS, ours)


def _wiki(match: re.Match[str], target: str, alias: str) -> str:
    """`[[target|alias]]` where `match` stands: in a table the pipe is escaped, but for a
    link that is `[[…]]` already and has it plain."""
    text, near = match.string, 500  # bounded: a line may be the whole text
    before = text[max(0, match.start() - near) : match.start()].rpartition("\n")[2]
    after = text[match.end() : match.end() + near].partition("\n")[0]
    plain = match.re is WIKI and "\\|" not in match[2]
    pipe = "\\|" if not plain and "|" in WIKI.sub("", before + after) else "|"
    return f"[[{target}{pipe if alias else ''}{alias.replace('|', pipe)}]]"


def named(markdown: str, files: Files, folder: str) -> set[uuid.UUID]:
    """The files the text of a note links or embeds."""
    return linked(from_vault(markdown, files, folder))


def linked(markdown: str) -> set[uuid.UUID]:
    """The attachments the text of a page links."""
    where = code.Code(markdown)
    return {uuid.UUID(m[3]) for m in OURS.finditer(markdown) if not where.holds(m.start())}


def has_wiki_links(markdown: str) -> bool:
    where = code.Code(markdown)
    return any(not where.holds(match.start()) for match in WIKI.finditer(markdown))


def _joined(folder: str, target: str) -> str | None:
    """`target` seen from `folder`, None when it leaves the vault."""
    path = folder.split("/") if folder else []
    for part in target.split("/"):
        if part == "..":
            if not path:
                return None
            path.pop()
        elif part not in ("", "."):
            path.append(part)
    return "/".join(path)
