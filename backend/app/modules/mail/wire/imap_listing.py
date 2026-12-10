"""Lists of the inbox over IMAP (plan M11 decision 13: huge mailboxes), in the pool's
thread on a signed-in client.

- `listing`: newest first, in UID windows downward from `before` (or from
  `UIDNEXT`): `WINDOW` UIDs, doubled each time, at most `WINDOWS` windows a request;
  never `SEARCH ALL`, never a `FETCH` without bounds. A page holds at most 50 mails;
  when the windows are spent before the page is full, the page says where to go on
  (`next` is the lowest UID looked at).
- `searching`: `UID SEARCH [CHARSET UTF-8] [UID 1:<before − 1>] SINCE <a year ago>
  TEXT {n}` with the text as a literal (never quoted into the command), its answer
  at most `SEARCH_BYTES`, about a mebibyte (beyond: `mail.search_too_broad`).

A cursor of another UIDVALIDITY is `mail.cursor_stale`: the list starts again."""

from datetime import date, timedelta

from app.modules.mail import remote_ids
from app.modules.mail.provider import (
    CURSOR_STALE,
    MAX_PAGE,
    SEARCH_TOO_BROAD,
    Listing,
    MailFailed,
)
from app.modules.mail.provider import page_limit as checked_limit
from app.modules.mail.wire.imap_fetch import (
    LISTING_BYTES,
    PAGE,
    Inbox,
    answer,
    heads,
    inbox,
    uids_between,
    window_bytes,
)
from app.modules.mail.wire.imap_lines import LARGEST_UID, imap_date, search_uids
from app.modules.mail.wire.imap_session import BoundedIMAP4

WINDOW = 200
WINDOWS = 8
# A SEARCH answer is one line, and `imaplib` reads no line beyond `_MAXLINE` (a
# million bytes, pinned in `test_mail_library.py`): the bound sits just below it, so an
# answer too broad is ours to name.
SEARCH_BYTES = 1_000_000
SEARCH_DAYS = 365
# What one listing reads at most besides its setup: every window's UIDs and one page.
WINDOWS_BYTES = sum(window_bytes(WINDOW << step) for step in range(WINDOWS))
LIST_BYTES = WINDOWS_BYTES + LISTING_BYTES
SEARCH_CALL_BYTES = SEARCH_BYTES + LISTING_BYTES


def _below(box: Inbox, before: tuple[int, int] | None) -> int:
    """The highest UID a page may hold."""
    high = box.uidnext - 1
    if before is None:
        return high
    validity, uid = before
    if validity != box.validity:
        raise MailFailed(CURSOR_STALE)
    return min(high, uid - 1)


def _page(client: BoundedIMAP4, box: Inbox, found: list[int], limit: int) -> Listing:
    """`found` newest first; more than `limit` of them: the next page starts below the
    last one shown."""
    shown = found[:limit]
    following = (
        remote_ids.imap_id(box.validity, shown[-1]) if len(found) > limit and shown else None
    )
    return Listing(items=heads(client, box.validity, shown), next=following)


def page_limit(limit: int) -> int:
    assert PAGE == MAX_PAGE
    return checked_limit(limit)


def listing(client: BoundedIMAP4, before: tuple[int, int] | None, limit: int) -> Listing:
    page_limit(limit)
    box = inbox(client)
    high = _below(box, before)
    found: list[int] = []
    lowest, width = high + 1, WINDOW
    for _ in range(WINDOWS):
        if box.exists == 0 or high < 1:
            break
        lowest = max(1, high - width + 1)
        found += reversed(uids_between(client, lowest, high))
        if len(found) > limit:
            break
        high, width = lowest - 1, width * 2
    page = _page(client, box, found, limit)
    if page.next is None and len(found) <= limit and lowest > 1 and box.exists:
        return Listing(page.items, remote_ids.imap_id(box.validity, lowest))
    return page


def searching(
    client: BoundedIMAP4, text: str, before: tuple[int, int] | None, limit: int, today: date
) -> Listing:
    page_limit(limit)
    box = inbox(client)
    high = _below(box, before) if before is not None else LARGEST_UID
    if high < 1:
        return Listing([], None)
    words = text.encode()
    criteria = [] if words.isascii() else ["CHARSET", "UTF-8"]
    if before is not None:
        criteria += ["UID", f"1:{high}"]
    criteria += ["SINCE", imap_date(today - timedelta(days=SEARCH_DAYS)), "TEXT"]
    with client.bounded(SEARCH_BYTES, literal=0, code=SEARCH_TOO_BROAD):
        data = answer(client, "SEARCH", *criteria, literal=words)
    found = sorted(search_uids(data, 1, high, most=SEARCH_BYTES // 2), reverse=True)
    return _page(client, box, found, limit)
