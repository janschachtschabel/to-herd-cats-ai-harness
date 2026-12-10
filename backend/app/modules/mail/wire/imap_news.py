"""What is new in the inbox over IMAP (plan M11 decision 17, for Task 15b's intake), in
the pool's thread on a signed-in client. Oldest first, at most `NEWS_LIMIT` mails a
call; the cursor is `<uidvalidity>-<the next UID to look at>`.

- With a cursor of this UIDVALIDITY: UID windows upward from it (as the list's,
  `WINDOW` doubled, at most `WINDOWS`), never past `UIDNEXT`.
- Without one, or when the UIDVALIDITY changed (`reset`): only what arrived at or
  after `floor`. `UID SEARCH SINCE <the day before floor>` (IMAP's SINCE is a day,
  read in the server's zone), then the first candidate that arrived at or after
  `floor` by halving (at most about 18 one-line FETCHes, never one for every
  candidate); arrival rises with the UID, and each mail of the page is judged by its
  own arrival again. Nothing from before `floor` is taken, nothing twice: the cursor
  goes on after the last mail given.
"""

from datetime import datetime, timedelta

from app.modules.mail import remote_ids
from app.modules.mail.provider import News
from app.modules.mail.wire.imap_fetch import (
    LINE_BYTES,
    Inbox,
    answer,
    heads,
    inbox,
    internal_date,
    uids_between,
)
from app.modules.mail.wire.imap_lines import LARGEST_UID, imap_date, search_uids
from app.modules.mail.wire.imap_listing import LIST_BYTES, SEARCH_BYTES, WINDOW, WINDOWS
from app.modules.mail.wire.imap_session import BoundedIMAP4

NEWS_LIMIT = 50
HALVINGS = 20  # 2^20 candidates: more than a SEARCH answer of SEARCH_BYTES holds
NEWS_BYTES = LIST_BYTES + SEARCH_BYTES + HALVINGS * LINE_BYTES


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
        cursor=remote_ids.imap_id(box.validity, min(following, LARGEST_UID)),
        reset=False,
    )


def _first_from(client: BoundedIMAP4, candidates: list[int], floor: datetime) -> int:
    low, high = 0, len(candidates)
    while low < high:
        middle = (low + high) // 2
        arrived = internal_date(client, candidates[middle])
        if arrived is None or arrived < floor:
            low = middle + 1
        else:
            high = middle
    return low


def _since(client: BoundedIMAP4, box: Inbox, floor: datetime, *, reset: bool) -> News:
    day = imap_date((floor - timedelta(days=1)).date())
    with client.bounded(SEARCH_BYTES, literal=0):
        data = answer(client, "SEARCH", "SINCE", day)
    candidates = sorted(search_uids(data, 1, LARGEST_UID, most=SEARCH_BYTES // 2))
    start = _first_from(client, candidates, floor)
    taken = candidates[start : start + NEWS_LIMIT]
    following = taken[-1] + 1 if len(candidates) - start > NEWS_LIMIT else box.uidnext
    items = [item for item in heads(client, box.validity, taken) if item.date >= floor]
    return News(
        items=items,
        cursor=remote_ids.imap_id(box.validity, min(following, LARGEST_UID)),
        reset=reset,
    )


def news(client: BoundedIMAP4, since: tuple[int, int] | None, floor: datetime) -> News:
    box = inbox(client)
    if since is not None and since[0] == box.validity:
        return _onward(client, box, since[1])
    return _since(client, box, floor, reset=since is not None)
