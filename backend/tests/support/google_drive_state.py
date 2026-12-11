"""The Drive stub's state (`tests/support/google_drive_stub.py`): its files, what it
refuses and how it answers, and the log of what it was asked."""

import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Any

NAMES = ["drive.test", "elsewhere.test"]
BASE = "/drive/v3"
FOLDER = "application/vnd.google-apps.folder"
CORPORA = frozenset({"user", "drive", "domain", "allDrives"})


@dataclass
class StubFile:
    id: str
    name: str
    mime: str = "text/plain"
    parents: list[str] = field(default_factory=list)
    content: bytes = b""
    exports: dict[str, bytes] = field(default_factory=dict)
    modified: str = "2026-12-01T09:30:00.000Z"
    shared_drive: bool = False
    trashed: bool = False

    def resource(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "mimeType": self.mime,
            "modifiedTime": self.modified,
            "parents": list(self.parents),
        }
        if not self.mime.startswith("application/vnd.google-apps."):
            body["size"] = str(len(self.content))
        if self.shared_drive:
            body["driveId"] = "0AShared"
        return body


@dataclass(frozen=True)
class Logged:
    method: str
    host: str
    path: str
    query: dict[str, str]
    headers: dict[str, str]


@dataclass(frozen=True)
class Scripted:
    status: int
    reason: str | None = None
    retry_after: str | None = None
    location: str | None = None


@dataclass
class DriveStubState:
    files: dict[str, StubFile] = field(default_factory=dict)
    tokens: set[str] | None = None
    refused: set[str] = field(default_factory=set)
    forbidden: set[str] = field(default_factory=set)
    unreadable: set[str] = field(default_factory=set)
    # Google documents whose export Google refuses as too large (403
    # `exportSizeLimitExceeded`, its 10 MB limit; review M11 R6-3, to be confirmed at J1).
    export_too_large: set[str] = field(default_factory=set)
    # Files only some tokens open (file id → those tokens); another token is answered
    # 404, as Google answers a file an account cannot see (task 4).
    only: dict[str, set[str]] = field(default_factory=dict)
    strict_parents: bool = True
    incomplete: bool = False
    all_drives: bool = True
    max_query: int = 4000
    huge: int = 0
    packed: bool = False
    drip: float = 0.0
    chunk: int = 1024
    # `about.get`: the account a token reaches (`subjects` by token, else `subject`).
    subject: str = "permission-1"
    subjects: dict[str, str] = field(default_factory=dict)
    scripted: deque[Scripted] = field(default_factory=deque)
    searched: list[str] = field(default_factory=list)
    log: list[Logged] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        fresh = DriveStubState()
        for name in fresh.__dataclass_fields__:
            if name != "lock":
                setattr(self, name, getattr(fresh, name))

    def add(self, file_id: str, name: str, **kwargs: Any) -> StubFile:
        made = StubFile(file_id, name, **kwargs)
        self.files[file_id] = made
        return made

    def fail(self, status: int, reason: str | None = None, **kwargs: Any) -> None:
        self.scripted.append(Scripted(status, reason, **kwargs))

    def requests(self) -> list[Logged]:
        return [r for r in self.log if r.path.startswith(BASE)]
