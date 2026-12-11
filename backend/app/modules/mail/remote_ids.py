"""The fixed forms of a provider's ids (plan M11 decision 11, I11): an id from an
address or an argument reaches an IMAP command or a Google address only in one of
these forms; anything else is `InvalidRemoteId`, a 404 before any command is made.

- IMAP: `<uidvalidity>-<uid>`, both decimal without leading zeros, 1 to 2^32 − 1.
- Gmail: `[0-9a-f]{1,32}`.
- An attachment: its index, 0 to 99.
- A route takes either provider's form (`any_form`), the service the form of the
  mailbox's kind (`of_kind`), both before any command is made (Task 12).
- An IMAP cursor (Task 9b): the form of an IMAP id, `InvalidCursor` otherwise. A
  cursor of news (`imap_news_cursor`) may carry a third number while a reset is under
  way: `<uidvalidity>-<next>-<below>`, 2 ≤ below ≤ next.
- Gmail cursors (Task 10): a list's next page `p.<token>`, news from a history id
  `h.<id>`, its history read on from a page `h.<id>.<token>` (the call began at `id`
  and left pages to read: review R10-3) and, while a reset walks the inbox since the
  floor, `r.<id>.<token>` (the history id to go on from once the walk ends and its
  next page); a token `[0-9A-Za-z_-]{1,256}`, a history id 1 to 20 digits.
  `news_under_way` says whether a news cursor of either provider has more to read
  right away (a reset under way, or history pages left).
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
_PAGE = r"[0-9A-Za-z_-]{1,256}"  # the form of a page token
_GMAIL_PAGE = re.compile(rf"p\.({_PAGE})", re.ASCII)
_HISTORY = r"[1-9][0-9]{0,19}"
_GMAIL_NEWS = re.compile(rf"h\.({_HISTORY})(?:\.({_PAGE}))?|r\.({_HISTORY})\.({_PAGE})", re.ASCII)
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


def any_form(value: object) -> str:
    """An id of either provider's form (a route's check, before the mailbox is known)."""
    if isinstance(value, str) and _GMAIL.fullmatch(value) is not None:
        return value
    imap(value)
    assert isinstance(value, str)
    return value


def of_kind(kind: str, value: object) -> str:
    """An id of the form of a mailbox of `kind` (`imap` or `gmail`)."""
    if kind == "gmail":
        return gmail(value)
    if kind == "imap":
        imap(value)
        assert isinstance(value, str)
        return value
    raise InvalidRemoteId()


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


def gmail_page(value: object) -> str:
    """The page token of a Gmail list cursor."""
    found = _GMAIL_PAGE.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        raise InvalidCursor()
    return found.group(1)


def gmail_page_cursor(token: str) -> str:
    """The list cursor of Gmail's next page token (`ValueError` for any other form)."""
    if _GMAIL_PAGE.fullmatch(f"p.{token}") is None:
        raise ValueError("a page token is 1 to 256 of [0-9A-Za-z_-]")
    return f"p.{token}"


class GmailNews(NamedTuple):
    """Where Gmail news goes on: the history after `history`; while `page` is set, a
    reset still walks the inbox since the floor from that page; while `onward` is
    set, the history after `history` is read on from that page of Gmail's."""

    history: int
    page: str | None = None
    onward: str | None = None


def gmail_news_cursor(value: object) -> GmailNews:
    found = _GMAIL_NEWS.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        raise InvalidCursor()
    if found.group(1) is not None:
        return GmailNews(int(found.group(1)), onward=found.group(2))
    return GmailNews(int(found.group(3)), found.group(4))


def gmail_news_text(at: GmailNews) -> str:
    """The text of a Gmail news cursor, as `gmail_news_cursor` reads it back."""
    if at.page is not None:
        text = f"r.{at.history}.{at.page}"
    elif at.onward is not None:
        text = f"h.{at.history}.{at.onward}"
    else:
        text = f"h.{at.history}"
    if at.page is not None and at.onward is not None or _GMAIL_NEWS.fullmatch(text) is None:
        raise ValueError("a history id of 1 to 20 digits and a page token")
    return text


def news_under_way(value: str) -> bool:
    """More to read right away (IMAP's three numbers, Gmail's `r.` form or history
    pages left, `h.<id>.<token>`): ask `news` again at once, keeping the reset's
    floor."""
    if _IMAP_NEWS.fullmatch(value) is not None or value.startswith("r."):
        return True
    found = _GMAIL_NEWS.fullmatch(value)
    return found is not None and found.group(2) is not None
