"""Gmail's answers as the provider's values, pure (plan M11 decision 11, task 10).

- `failure(error)`: a `google.*` failure as a `MailFailed` (I9: codes only). Google
  refusing the grant is `NotAuthorized`, asking to wait `Throttled` (whole seconds),
  refusing the whole account or project `mail.account_refused`; the transport's codes
  keep their meaning (`timeout`, `blocked`, `tls`, `unreachable`), a 5xx or a token
  that cannot be renewed just now is `mail.unreachable`, an answer beyond its cap
  `mail.too_large` (the caller decides what that means); anything else (an answer
  that does not read, a 4xx) `mail.protocol`.
- `listed(data)`: one `messages.get?format=metadata` answer as a `Listed`: the id in
  its fixed form, the head rebuilt from Gmail's header list (`head_of`: one line per
  field, its line breaks and controls out, read by `headers.read_head` as any head),
  `sizeEstimate`, seen = no `UNREAD` label, `internalDate` in UTC (None outside
  1970–2399). An answer off these forms is `mail.protocol`.
- `phrase(text)`: the search text as one quoted phrase of Gmail's `q` (a `"` and a
  `\\` escaped), so its operators stay text; `after(when)` the bound in epoch seconds.
- `ids_of`, `history_of`, `history_id_of`: listings, history pages and the profile's
  history id, checked.
"""

import re
from datetime import UTC, datetime
from typing import Any, NamedTuple

from app.core.google_api import (
    ACCOUNT_REFUSED as GOOGLE_ACCOUNT_REFUSED,
)
from app.core.google_api import (
    GoogleError,
    Throttled,
    json_of,
)
from app.core.google_api import (
    NotAuthorized as GoogleNotAuthorized,
)
from app.modules.mail import provider
from app.modules.mail.mime.headers import MAX_HEAD_SCAN, read_head
from app.modules.mail.provider import Listed, MailFailed, NotAuthorized
from app.modules.mail.remote_ids import InvalidRemoteId, gmail

LISTED = ("From", "Subject", "Date", "Message-ID", "Content-Type")
_FIELD_NAME = re.compile(r"[!-9;-~]{1,76}", re.ASCII)
_CONTROLS = re.compile(r"[\x00-\x08\x0a-\x1f\x7f]")
_DIGITS = re.compile(r"[0-9]{1,20}", re.ASCII)
_EARLIEST = datetime(1970, 1, 1, tzinfo=UTC)
_LATEST = datetime(2400, 1, 1, tzinfo=UTC)
_BY_CODE = {
    "google.timeout": provider.TIMEOUT,
    "google.blocked": provider.BLOCKED,
    "google.origin_refused": provider.BLOCKED,
    "google.tls": provider.TLS,
    "google.unreachable": provider.UNREACHABLE,
    "google.credential_unavailable": provider.UNREACHABLE,
    "google.secret_key_missing": provider.UNREACHABLE,
    "google.too_large": provider.TOO_LARGE,
    GOOGLE_ACCOUNT_REFUSED: provider.ACCOUNT_REFUSED,
}


def failure(error: GoogleError) -> MailFailed:
    if isinstance(error, GoogleNotAuthorized):
        return NotAuthorized()
    if isinstance(error, Throttled):
        return provider.Throttled(max(1, int(error.retry_after.total_seconds())))
    code = _BY_CODE.get(error.code)
    if code is None and error.code.startswith("google.http_5"):
        code = provider.UNREACHABLE
    return MailFailed(code or provider.PROTOCOL)


class Unreadable(MailFailed):
    """An answer of Gmail off its documented form."""

    def __init__(self) -> None:
        super().__init__(provider.PROTOCOL)


def json_object(body: bytes) -> dict[str, Any]:
    found = json_of(body)
    if not isinstance(found, dict):
        raise Unreadable()
    return found


def _id(value: object) -> str:
    try:
        return gmail(value)
    except InvalidRemoteId:
        raise Unreadable() from None


def thread_of(data: dict[str, Any]) -> str | None:
    """The mail's `threadId` in Gmail's id form, else None (a reply then starts its own
    thread at Gmail; task 13)."""
    try:
        return gmail(data.get("threadId"))
    except InvalidRemoteId:
        return None


def _number(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    if isinstance(value, str) and _DIGITS.fullmatch(value):
        return int(value)
    raise Unreadable()


def date_of(millis: int) -> datetime | None:
    try:
        when = datetime.fromtimestamp(millis / 1000, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
    return when if _EARLIEST <= when < _LATEST else None


def head_of(data: dict[str, Any]) -> bytes:
    """The head of a `metadata` answer as the lines of a mail's head, then a blank
    line; at most `MAX_HEAD_SCAN` bytes, fields beyond left out."""
    payload = data.get("payload")
    fields = payload.get("headers") if isinstance(payload, dict) else None
    lines: list[bytes] = []
    size = 2
    for field in fields if isinstance(fields, list) else ():
        if not isinstance(field, dict):
            continue
        name, value = field.get("name"), field.get("value")
        if not isinstance(name, str) or not isinstance(value, str):
            continue
        if _FIELD_NAME.fullmatch(name) is None:
            continue
        line = f"{name}: {_CONTROLS.sub(' ', value)}\r\n".encode("utf-8", "replace")
        if size + len(line) > MAX_HEAD_SCAN:
            break
        lines.append(line)
        size += len(line)
    return b"".join(lines) + b"\r\n"


class Described(NamedTuple):
    remote_id: str
    size: int  # Gmail's `sizeEstimate`
    seen: bool
    date: datetime | None


def described(data: dict[str, Any]) -> Described:
    labels = data.get("labelIds", [])
    if not isinstance(labels, list):
        raise Unreadable()
    return Described(
        _id(data.get("id")),
        _number(data.get("sizeEstimate", 0)),
        "UNREAD" not in labels,
        date_of(_number(data.get("internalDate", 0))),
    )


def listed(data: dict[str, Any]) -> Listed:
    seen = described(data)
    return Listed(seen.remote_id, read_head(head_of(data)), seen.size, seen.seen, seen.date)


def phrase(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def after(when: datetime) -> str:
    return f"after:{max(0, int(when.timestamp()))}"


def ids_of(data: dict[str, Any]) -> tuple[list[str], str | None]:
    """The ids of a `messages.list` page (each once) and its next page token."""
    found = data.get("messages", [])
    if not isinstance(found, list):
        raise Unreadable()
    ids = list(dict.fromkeys(_id(m.get("id") if isinstance(m, dict) else None) for m in found))
    return ids, _token(data.get("nextPageToken"))


def _token(value: object) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise Unreadable()
    return value


class HistoryPage(NamedTuple):
    records: list[tuple[int, list[str]]]  # (record id, ids of the mails it added)
    next: str | None
    history_id: int


def history_of(data: dict[str, Any]) -> HistoryPage:
    records: list[tuple[int, list[str]]] = []
    found = data.get("history", [])
    if not isinstance(found, list):
        raise Unreadable()
    for record in found:
        if not isinstance(record, dict):
            raise Unreadable()
        added = record.get("messagesAdded", [])
        if not isinstance(added, list):
            raise Unreadable()
        ids = []
        for entry in added:
            message = entry.get("message") if isinstance(entry, dict) else None
            if not isinstance(message, dict):
                raise Unreadable()
            labels = message.get("labelIds")
            if not isinstance(labels, list) or "INBOX" in labels:  # asked by INBOX
                ids.append(_id(message.get("id")))
        records.append((_number(record.get("id")), ids))
    return HistoryPage(records, _token(data.get("nextPageToken")), history_id_of(data))


def history_id_of(data: dict[str, Any]) -> int:
    found = _number(data.get("historyId"))
    if found == 0:
        raise Unreadable()
    return found
