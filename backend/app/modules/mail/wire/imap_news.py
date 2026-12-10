"""What is new in the inbox over IMAP (plan M11 decision 17, for Task 15b's intake), in
the pool's thread on a signed-in client. At most `NEWS_LIMIT` mails a call; the cursor
(`remote_ids.NewsCursor`) is `<uidvalidity>-<the next UID to look at>`, and while a
reset is under way `…-<below>` besides.

- With a cursor of this UIDVALIDITY: UID windows upward from it (as the list's,
  `WINDOW` doubled, at most `WINDOWS`), never past `UIDNEXT`; oldest first.
- Without one, or when the UIDVALIDITY changed (`reset`): only what arrived at or
  after `floor`, wherever its UID lies (review R9b-2: a mail moved or copied into the
  inbox keeps its old arrival under a new, higher UID, so arrival does not rise with
  the UID). `UID SEARCH UID <low>:<high> SINCE <the day before floor>` (IMAP's SINCE
  is a day, read in the server's zone) over UID windows downward from the `UIDNEXT`
  of the reset's first `EXAMINE` (`WINDOW` doubled up to `RESET_WIDTH`, at most
  `RESET_WINDOWS` a call); each answer is bounded by its window's width, never by the
  mailbox (R9b-6). Each mail found is judged by its own arrival (an unknown arrival is
  taken: the server's SINCE took it). A call gives the highest `NEWS_LIMIT` it found,
  oldest first within the page; what it did not reach the next call goes on with from
  where it stopped (`below`), so a reset gives the newest mails first, page by page.
  Once it reaches UID 1 the cursor goes on upward from that first `UIDNEXT`: a mail
  that arrived meanwhile has a UID at or above it and comes then, never twice (R9b-5).
"""

from datetime import datetime, timedelta

from app.modules.mail.provider import News
from app.modules.mail.remote_ids import NewsCursor, news_cursor
from app.modules.mail.wire.imap_fetch import (
    LISTING_BYTES,
    Inbox,
    answer,
    heads,
    inbox,
    uids_between,
    window_bytes,
)
from app.modules.mail.wire.imap_lines import LARGEST_UID, imap_date, search_uids
from app.modules.mail.wire.imap_listing import LIST_BYTES, WINDOW, WINDOWS
from app.modules.mail.wire.imap_session import BoundedIMAP4

NEWS_LIMIT = 50
RESET_WIDTH = WINDOW << 8  # 51,200 UIDs: an answer of at most about 560 KB
RESET_WINDOWS = 12  # 255,800 UIDs a call at most


def reset_widths() -> list[int]:
    return [min(WINDOW << step, RESET_WIDTH) for step in range(RESET_WINDOWS)]


# What a call reads at most besides its setup: its windows' answers and one page (an
# onward call reads less, `LIST_BYTES`).
NEWS_BYTES = sum(window_bytes(width) for width in reset_widths()) + LISTING_BYTES
assert NEWS_BYTES >= LIST_BYTES


def _onward(client: BoundedIMAP4, box: Inbox, start: int) -> News:
    found: list[int] = []
    scanned, width = start - 1, WINDOW
    for _ in range(WINDOWS):
        if start > box.uidnext - 1 or box.exists == 0:
            break
        high = min(start + width - 1, box.uidnext - 1)
        found += uids_between(client, start, high)
        scanned = high
        if len(found) >= NEWS_LIMIT:
            break
        start, width = high + 1, width * 2
    taken = found[:NEWS_LIMIT]
    following = taken[-1] + 1 if len(found) > NEWS_LIMIT else scanned + 1
    return News(
        items=heads(client, box.validity, taken),
        cursor=news_cursor(NewsCursor(box.validity, min(following, LARGEST_UID))),
        reset=False,
    )


def _since_in(client: BoundedIMAP4, low: int, high: int, day: str) -> list[int]:
    """The UIDs from `low` to `high` that arrived on `day` or later, highest first."""
    width = high - low + 1
    with client.bounded(window_bytes(width), literal=0):
        data = answer(client, "SEARCH", "UID", f"{low}:{high}", "SINCE", day)
    return sorted(search_uids(data, low, high, most=width), reverse=True)


def _scan(
    client: BoundedIMAP4, box: Inbox, at: NewsCursor, floor: datetime, *, reset: bool
) -> News:
    """A reset's windows downward from `at.below`; `at.next` is where it goes on after."""
    day = imap_date((floor - timedelta(days=1)).date())
    top = min(at.next, box.uidnext)
    below = min(at.below or top, top)
    found: list[int] = []
    for width in reset_widths():
        if below <= 1 or box.exists == 0:
            break
        low = max(1, below - width)
        found += _since_in(client, low, below - 1, day)
        below = low
        if len(found) >= NEWS_LIMIT:
            break
    taken = found[:NEWS_LIMIT]
    if len(found) > NEWS_LIMIT:
        below = taken[-1]  # the rest of the last window is searched again next time
    if box.exists == 0:
        below = 1
    shown = heads(client, box.validity, sorted(taken))
    return News(
        items=[item for item in shown if item.date is None or item.date >= floor],
        cursor=news_cursor(NewsCursor(box.validity, top, below if below > 1 else None)),
        reset=reset,
    )


def news(client: BoundedIMAP4, since: NewsCursor | None, floor: datetime) -> News:
    box = inbox(client)
    if since is not None and since.validity == box.validity:
        if since.below is None:
            return _onward(client, box, since.next)
        return _scan(client, box, since, floor, reset=False)
    first = NewsCursor(box.validity, box.uidnext, box.uidnext)
    return _scan(client, box, first, floor, reset=since is not None)
