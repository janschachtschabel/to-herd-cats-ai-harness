"""What Google says about a file or folder (plan M11 task 2), as plain values read from
its JSON: an item whose id is not of the fixed form, or that lacks a name or type, is
no item (`from_json` gives None); a parent of another form is left out. The name is
held for the caller, never shown in a `repr`, a log or an error."""

from dataclasses import dataclass, field
from datetime import datetime

from app.modules.drive.ids import FOLDER_MIME, InvalidId, file_id, page_token

__all__ = ["FOLDER_MIME", "Listing", "RemoteFile", "from_json", "listing_from"]
MAX_NAME_CHARS = 1024


@dataclass(frozen=True, slots=True)
class RemoteFile:
    id: str
    name: str = field(repr=False)
    mime: str
    is_folder: bool
    size: int | None
    modified: datetime | None
    parents: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Listing:
    """A page of files; `truncated` when Google said its search may miss some
    (`incompleteSearch`, R2-4) or a search left out a folder it could not settle;
    `dropped` the folders a search left out (gone, or not to be judged)."""

    files: tuple[RemoteFile, ...]
    next_page: str | None
    truncated: bool = False
    dropped: tuple[str, ...] = ()


def _id(value: object) -> str | None:
    try:
        return file_id(value) if isinstance(value, str) else None
    except InvalidId:
        return None


def _size(value: object) -> int | None:
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 19:
        return int(value)
    return None


def _modified(value: object) -> datetime | None:
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        found = datetime.fromisoformat(value)
    except ValueError:
        return None
    return found if found.tzinfo is not None else None


def _text(value: object, limit: int) -> str | None:
    if not isinstance(value, str) or not value or len(value) > limit:
        return None
    return "".join(c if c.isprintable() else " " for c in value)


def from_json(data: object) -> RemoteFile | None:
    if not isinstance(data, dict):
        return None
    found, name = _id(data.get("id")), _text(data.get("name"), MAX_NAME_CHARS)
    mime = _text(data.get("mimeType"), 255)
    if found is None or name is None or mime is None:
        return None
    parents = data.get("parents")
    kept = tuple(p for p in map(_id, parents if isinstance(parents, list) else []) if p)
    return RemoteFile(
        found,
        name,
        mime,
        mime == FOLDER_MIME,
        _size(data.get("size")),
        _modified(data.get("modifiedTime")),
        kept,
    )


def listing_from(data: object) -> Listing | None:
    """A page of `files.list`; None for an answer of another shape. Items that are no
    item are left out; a next page token of another form ends the listing;
    `incompleteSearch` true makes it `truncated`."""
    if not isinstance(data, dict) or not isinstance(data.get("files", []), list):
        return None
    files = tuple(f for f in map(from_json, data.get("files", [])) if f is not None)
    token = data.get("nextPageToken")
    try:
        next_page = page_token(token) if isinstance(token, str) else None
    except InvalidId:
        next_page = None
    return Listing(files, next_page, data.get("incompleteSearch") is True)
