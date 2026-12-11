"""The state behind the Gmail stub (`gmail_stub.py`, plan M11 tasks 10 and 11): the
account's profile, its messages with labels, the history of what was added, what was
sent, scripted failures and the log of every request. Made-up mail only."""

import base64
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, NamedTuple

BASE = "/gmail/v1"
NAMES = ["gmail.test"]
ADDRESS = "team.mail@example.com"
FIRST_HISTORY = 100


class Logged(NamedTuple):
    method: str
    path: str
    query: list[tuple[str, str]]
    token: str


@dataclass
class Scripted:
    """A failure for requests whose path ends with `path` (any path when empty)."""

    path: str
    status: int
    reason: str | None = None
    retry_after: str | None = None
    times: int = 1


@dataclass
class Message:
    id: str
    thread_id: str
    raw: bytes
    internal: datetime
    labels: set[str]
    history_id: int


@dataclass
class GmailState:
    address: str = ADDRESS
    by_token: dict[str, str] = field(default_factory=dict)
    refused: set[str] = field(default_factory=set)
    fail: int | None = None  # every request answers this status
    log: list[Logged] = field(default_factory=list)
    messages: dict[str, Message] = field(default_factory=dict)
    history: list[tuple[int, str]] = field(default_factory=list)  # (record id, message id)
    history_id: int = FIRST_HISTORY
    history_floor: int = 0  # a start below it is 404 (the history expired)
    gone: set[str] = field(default_factory=set)  # listed, but `messages.get` is 404
    size_estimates: dict[str, int] = field(default_factory=dict)  # else the raw's length
    sent: list[dict[str, Any]] = field(default_factory=list)
    scripted: list[Scripted] = field(default_factory=list)
    head_delay: float = 0.0  # seconds each `messages.get` waits
    in_flight: int = 0
    most_in_flight: int = 0
    tokens: dict[str, tuple[int, str]] = field(default_factory=dict)  # page token → after
    counter: int = 0

    def reset(self) -> None:
        fresh = GmailState()
        for name in fresh.__dataclass_fields__:
            setattr(self, name, getattr(fresh, name))

    def put(
        self,
        raw: bytes,
        *,
        arrived: datetime,
        seen: bool = False,
        labels: tuple[str, ...] = ("INBOX",),
        thread: str | None = None,
    ) -> str:
        self.counter += 1
        message_id = f"18c{self.counter:013x}"
        self.history_id += 1
        found = set(labels) | (set() if seen else {"UNREAD"})
        self.messages[message_id] = Message(
            message_id, thread or message_id, raw, arrived, found, self.history_id
        )
        self.history.append((self.history_id, message_id))
        return message_id

    def expire_history(self) -> None:
        """Every start before the current history id is too old (Gmail's 404)."""
        self.history_floor = self.history_id

    def script(self, path: str, status: int, **values: Any) -> None:
        self.scripted.append(Scripted(path, status, **values))

    def scripted_for(self, path: str) -> Scripted | None:
        for entry in self.scripted:
            if entry.times > 0 and path.endswith(entry.path):
                entry.times -= 1
                return entry
        return None

    def requests(self, method: str, path_end: str = "") -> list[Logged]:
        return [r for r in self.log if r.method == method and r.path.endswith(path_end)]

    def page_token(self, after: tuple[int, str]) -> str:
        token = str(4_000_000_000 + len(self.tokens))
        self.tokens[token] = after
        return token


def ordered(messages: list[Message]) -> list[Message]:
    return sorted(messages, key=key_of, reverse=True)


def key_of(message: Message) -> tuple[int, str]:
    return (millis(message.internal), message.id)


def millis(when: datetime) -> int:
    return int(when.astimezone(UTC).timestamp() * 1000)


def size_of(state: GmailState, message: Message) -> int:
    return state.size_estimates.get(message.id, len(message.raw))


def headers_of(raw: bytes) -> list[dict[str, str]]:
    head = raw.split(b"\r\n\r\n", 1)[0].decode("utf-8", "replace")
    unfolded = re.sub(r"\r\n(?=[ \t])", "", head)
    found = []
    for line in unfolded.split("\r\n"):
        name, colon, value = line.partition(":")
        if colon:
            found.append({"name": name, "value": value.strip()})
    return found


def described(state: GmailState, message: Message, form: str, wanted: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": message.id,
        "threadId": message.thread_id,
        "labelIds": sorted(message.labels),
        "historyId": str(message.history_id),
        "internalDate": str(millis(message.internal)),
        "sizeEstimate": size_of(state, message),
        "snippet": "",
    }
    if form == "metadata":
        names = {name.lower() for name in wanted}
        out["payload"] = {
            "mimeType": "text/plain",
            "headers": [
                h for h in headers_of(message.raw) if not names or h["name"].lower() in names
            ],
        }
    elif form == "raw":
        out["raw"] = base64.urlsafe_b64encode(message.raw).decode()
    return out
