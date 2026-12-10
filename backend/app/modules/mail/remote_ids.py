"""The fixed forms of a provider's ids (plan M11 decision 11, I11): an id from an
address or an argument reaches an IMAP command or a Google address only in one of
these forms; anything else is `InvalidRemoteId`, a 404 before any command is made.

- IMAP: `<uidvalidity>-<uid>`, both decimal without leading zeros, 1 to 2^32 − 1.
- Gmail: `[0-9a-f]{1,32}`.
- An attachment: its index, 0 to 99.
- An IMAP cursor (Task 9b): the form of an IMAP id, `InvalidCursor` otherwise. A
  cursor of news (`imap_news_cursor`) may carry a third number while a reset is under
  way: `<uidvalidity>-<next>-<below>`, 2 ≤ below ≤ next.
- A search text (Task 9b): 1 to 200 characters, no control character, not only
  blanks; `InvalidSearch` otherwise. It reaches a server only as a literal.

Only ASCII, the whole value, no line break at its end (`fullmatch`)."""

import re
from typing import NamedTuple

from app.core.errors import NotFound, ValidationFailed

_NUMBER = r"[1-9][0-9]{0,9}"
_IMAP = re.compile(rf"({_NUMBER})-({_NUMBER})", re.ASCII)
_IMAP_NEWS = re.compile(rf"({_NUMBER})-({_NUMBER})-({_NUMBER})", re.ASCII)
_GMAIL = re.compile(r"[0-9a-f]{1,32}", re.ASCII)
_ATTACHMENT = re.compile(r"0|[1-9][0-9]?", re.ASCII)
_LARGEST = 2**32 - 1
MAX_SEARCH = 200
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]")


class InvalidRemoteId(NotFound):
    code = "mail.not_found"

    def __init__(self) -> None:
        super().__init__("No such mail")


class InvalidCursor(ValidationFailed):
    code = "mail.cursor_invalid"

    def __init__(self) -> None:
        super().__init__("This list position cannot be read")


class InvalidSearch(ValidationFailed):
    code = "mail.search_invalid"

    def __init__(self) -> None:
        super().__init__("Search for 1 to 200 characters of plain text")


def _matched(pattern: re.Pattern[str], value: object) -> re.Match[str]:
    found = pattern.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        raise InvalidRemoteId()
    return found


def imap(value: object) -> tuple[int, int]:
    """`(uidvalidity, uid)` of an IMAP id."""
    found = _matched(_IMAP, value)
    validity, uid = int(found.group(1)), int(found.group(2))
    if validity > _LARGEST or uid > _LARGEST:
        raise InvalidRemoteId()
    return validity, uid


def imap_id(validity: int, uid: int) -> str:
    """The IMAP id of a message, as `imap` reads it back."""
    if not (0 < validity <= _LARGEST and 0 < uid <= _LARGEST):
        raise ValueError("uidvalidity and uid lie in 1 to 2^32 - 1")
    return f"{validity}-{uid}"


def gmail(value: object) -> str:
    return _matched(_GMAIL, value).group(0)


def attachment(value: object) -> int:
    return int(_matched(_ATTACHMENT, value).group(0))


def imap_cursor(value: object) -> tuple[int, int]:
    """`(uidvalidity, uid)` of an IMAP cursor."""
    try:
        return imap(value)
    except InvalidRemoteId:
        raise InvalidCursor() from None


class NewsCursor(NamedTuple):
    """Where IMAP news goes on: from `next` upward; while `below` is set, a reset is
    under way and the UIDs below it are still to be looked at since the floor."""

    validity: int
    next: int
    below: int | None = None


def imap_news_cursor(value: object) -> NewsCursor:
    """A cursor of `news`: an IMAP cursor, or one of three numbers."""
    found = _IMAP_NEWS.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        return NewsCursor(*imap_cursor(value))
    validity, following, below = (int(group) for group in found.groups())
    if validity > _LARGEST or following > _LARGEST or not 2 <= below <= following:
        raise InvalidCursor()
    return NewsCursor(validity, following, below)


def news_cursor(at: NewsCursor) -> str:
    """The text of a news cursor, as `imap_news_cursor` reads it back."""
    plain = imap_id(at.validity, at.next)
    if at.below is None:
        return plain
    if not 2 <= at.below <= at.next:
        raise ValueError("a reset goes on below 2 to next")
    return f"{plain}-{at.below}"


def search_text(value: object) -> str:
    if (
        not isinstance(value, str)
        or not 0 < len(value) <= MAX_SEARCH
        or not value.strip()
        or _CONTROL.search(value)
    ):
        raise InvalidSearch()
    return value
