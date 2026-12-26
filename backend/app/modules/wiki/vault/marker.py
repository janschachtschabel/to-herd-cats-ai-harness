"""What a vault exported from the app says about itself, in a file Obsidian does not show
(`.obsidian/to-herd-cats.json`): which page each file belongs to and whether AI may read it
(a note says that itself), the order of the pages, which Obsidian does not know, and the
titles that links between them name by the file."""

import json
import re
from dataclasses import dataclass, field
from typing import Self

from app.modules.wiki.models import MAX_TITLE_CHARS
from app.modules.wiki.vault import names

CONFIG = ".obsidian"
PATH = f"{CONFIG}/to-herd-cats.json"
MAX_BYTES = 4 * 1024 * 1024
_NO_TITLE = re.compile("[\x00\n\r\ud800-\udfff]")


LOOSE = ""  # the page of a file that belongs to the page for loose files


@dataclass(frozen=True, slots=True)
class FileMark:
    no_ai: bool  # locked itself or with its page or space
    page: str | None = None  # the page's path without `.md`; None: not said


@dataclass
class Marker:
    files: dict[str, FileMark] = field(default_factory=dict)  # by path
    order: list[str] = field(default_factory=list)  # pages without `.md`, siblings in order
    titles: dict[str, str] = field(default_factory=dict)  # `VaultTree.titles`
    invalid: bool = False  # there was one, but it cannot be read

    def dump(self) -> str:
        files = {path: {"no_ai": m.no_ai, "page": m.page} for path, m in self.files.items()}
        data = {"files": files, "order": self.order, "titles": self.titles}
        return json.dumps(data, ensure_ascii=False, indent=1)

    @classmethod
    def read(cls, raw: bytes | None) -> Self:
        try:
            data = json.loads((raw or b"").decode("utf-8"))
            files, order, titles = data["files"], data["order"], data.get("titles", {})
            if not (
                isinstance(files, dict) and isinstance(order, list) and isinstance(titles, dict)
            ):
                raise TypeError
            return cls(
                {names.key(path): _mark(said) for path, said in files.items()},
                [names.key(str(path)) for path in order],
                {names.key(name): title for name, title in titles.items() if _is_title(title)},
            )
        except (ValueError, TypeError, KeyError, RecursionError):
            return cls(invalid=True)

    def locks(self, path: str) -> bool:
        """Whether the file is locked for AI, in doubt yes: the marker cannot be read, or
        it locks files and does not know this one."""
        if self.invalid:
            return True
        mark = self.files.get(names.key(path))
        return any(m.no_ai for m in self.files.values()) if mark is None else mark.no_ai

    def page_of(self, path: str) -> str | None:
        """The path (`names.key`) of the page the file belongs to, `LOOSE`, or None."""
        mark = self.files.get(names.key(path))
        return None if mark is None or mark.page is None else names.key(mark.page)


def _mark(said: object) -> FileMark:
    """A file's mark; archives made before pages were named say the lock alone."""
    if not isinstance(said, dict):
        return FileMark(said is not False)
    page = said.get("page")
    return FileMark(said.get("no_ai") is not False, page if isinstance(page, str) else None)


def _is_title(title: object) -> bool:
    """One line that a page can store."""
    return (
        isinstance(title, str) and 0 < len(title) <= MAX_TITLE_CHARS and not _NO_TITLE.search(title)
    )
