"""What an import of a ZIP made and what it left out (`transfer.py`, `vault/importing.py`)."""

import zipfile
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Skipped:
    path: str  # the entry's name in the archive
    reason: str


@dataclass
class ImportResult:
    created: int = 0
    attachments: int = 0
    locked: int = 0  # of both, those locked for AI from the start
    skipped: list[Skipped] = field(default_factory=list)

    def skip(self, info: zipfile.ZipInfo, reason: str) -> None:
        self.skipped.append(Skipped(info.filename, reason))
