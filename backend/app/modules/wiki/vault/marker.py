"""What a vault exported from the app says about itself, in a file Obsidian does not show
(`.obsidian/to-herd-cats.json`): which files are locked for AI (a note says so itself), and
the order of the pages, which Obsidian does not know."""

import json
from dataclasses import dataclass, field
from typing import Self

from app.modules.wiki.vault import names

CONFIG = ".obsidian"
PATH = f"{CONFIG}/to-herd-cats.json"
MAX_BYTES = 4 * 1024 * 1024


@dataclass
class Marker:
    files: dict[str, bool] = field(default_factory=dict)  # path → locked for AI
    order: list[str] = field(default_factory=list)  # pages without `.md`, siblings in order
    invalid: bool = False  # there was one, but it cannot be read

    def dump(self) -> str:
        return json.dumps({"files": self.files, "order": self.order}, ensure_ascii=False, indent=1)

    @classmethod
    def read(cls, raw: bytes | None) -> Self:
        try:
            data = json.loads((raw or b"").decode("utf-8"))
            files, order = data["files"], data["order"]
            if not isinstance(files, dict) or not isinstance(order, list):
                raise TypeError
            return cls({names.key(path): locked is not False for path, locked in files.items()},
                       [names.key(str(path)) for path in order])  # fmt: skip
        except (ValueError, TypeError, KeyError, RecursionError):
            return cls(invalid=True)

    def locks(self, path: str) -> bool:
        """Whether the file is locked for AI, in doubt yes: the marker cannot be read, or
        it locks files and does not know this one."""
        if self.invalid:
            return True
        return self.files.get(names.key(path), any(self.files.values()))
