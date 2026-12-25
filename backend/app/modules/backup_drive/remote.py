"""What Google's answers say of our files in Drive, read strictly: whatever is not a copy
of ours reads as None, an answer that makes no sense is `google.invalid_answer`."""

import re
from dataclasses import dataclass, field
from datetime import datetime

from app.core.google_transport import Unavailable
from app.modules.drive import ids

SUFFIX = ".enc"
MARK, KEY, SOURCE, MADE = "herdBackup", "key", "source", "created"
COPY, SENDING = "copy", "sending"
INVALID = "google.invalid_answer"
_KEY = re.compile(r"[0-9a-f]{16}")


@dataclass(frozen=True, slots=True)
class Copy:
    id: str
    archive: str = field(repr=False)  # the archive's name, without our ending
    size: int
    made_at: datetime
    key_id: str
    source_id: str
    whole: bool  # checked after its upload
    sha256: str | None = None


def marked(value: str) -> str:
    return (
        f"appProperties has {{ key={ids.quoted(MARK)} and value={ids.quoted(value)} }}"
        " and trashed = false"
    )


def files(data: object) -> list[object]:
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, list):
        raise Unavailable(INVALID)
    return files


def id_of(data: object) -> str:
    try:
        return ids.file_id(str(data["id"])) if isinstance(data, dict) else ids.file_id("")
    except (KeyError, ids.InvalidId):
        raise Unavailable(INVALID) from None


def is_folder(data: object) -> bool:
    return (
        isinstance(data, dict)
        and data.get("mimeType") == ids.FOLDER_MIME
        and data.get("trashed") is False
    )


def copy_of(data: object) -> Copy | None:
    """A file of Google's answer as one of our copies, or None when it is none."""
    if not isinstance(data, dict) or data.get("trashed") is True:
        return None
    marks, name, digest = data.get("appProperties"), data.get("name"), data.get("sha256Checksum")
    if not isinstance(marks, dict) or marks.get(MARK) not in (COPY, SENDING):
        return None
    if not isinstance(name, str):
        return None
    try:
        made_at = datetime.fromisoformat(str(marks.get(MADE)))
        size = int(str(data.get("size")))
        file_id = id_of(data)
    except (ValueError, Unavailable):
        return None
    key_id = str(marks.get(KEY))
    if made_at.tzinfo is None or size < 0 or _KEY.fullmatch(key_id) is None:
        return None
    archive = name.removesuffix(SUFFIX)[:120]
    return Copy(
        file_id,
        archive,
        size,
        made_at,
        key_id,
        source_id=str(marks.get(SOURCE)),
        whole=marks[MARK] == COPY,
        sha256=digest if isinstance(digest, str) else None,
    )
