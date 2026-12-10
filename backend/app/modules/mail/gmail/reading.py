"""Reading a Gmail inbox (plan M11 decisions 11 and 13, task 10): lists, search and one
mail, within one `asking` call each.

- Lists and search: `messages.list` with `labelIds=INBOX` always (only the inbox,
  decision 11) and at most `limit` (≤ 50) ids; their heads by `messages.get
  ?format=metadata` with the five fields of a list (`mapping.LISTED`), at most eight
  at a time (`Asking.each`), the whole page within the call's deadline. A mail gone
  meanwhile (404) is left out; one whose head is beyond `HEAD_BYTES` is listed with
  an empty head from `format=minimal`, never hidden. Search: the text as one quoted
  phrase and `after:` a year ago by the provider's clock. The next page is Gmail's
  page token as the cursor `p.<token>` (`remote_ids.gmail_page`); a token Gmail no
  longer takes (400) is `mail.cursor_stale`.
- `fetch_text`: the head with every field first (`format=metadata`, `sizeEstimate`);
  a head beyond `FULL_HEAD_BYTES` falls back as a list does (`format=minimal`: the
  estimate, the head left out; review R10-6). `format=raw` only when the estimate is
  within the budget (decision 13), else the head alone, cut to the budget, `complete`
  False. A raw answer beyond its cap (the estimate was low) is the head too.
- `fetch_to`: `format=minimal` first: an estimate beyond `max_bytes` is
  `mail.too_large` before the mail is asked for; then `format=raw`, its decoded length
  judged before a byte is written. Gmail answers the raw mail inside JSON: the answer
  is held in memory, bounded by `raw_cap(max_bytes)` (≈ 4/3 of the cap); the raw
  value is found in its bytes and decoded slice by slice into the file in a worker
  thread (`raw_answer.py`, review R10-2), so the answer is the one copy and the event
  loop never waits on it; the file never holds more than `max_bytes`.
"""

import asyncio
from datetime import datetime, timedelta
from typing import IO

from app.core.google_api import Answer
from app.modules.mail import provider, remote_ids
from app.modules.mail.gmail import mapping, raw_answer
from app.modules.mail.gmail.asking import Asking
from app.modules.mail.mime.headers import read_head
from app.modules.mail.provider import Cursor, Fetched, Listed, Listing, MailFailed, Missing

LIST_BYTES = 64 * 1024
HEAD_BYTES = 256 * 1024
FULL_HEAD_BYTES = 1024 * 1024
MINIMAL_BYTES = 16 * 1024
JSON_OVERHEAD = 64 * 1024
SEARCH_DAYS = 365


def raw_cap(max_bytes: int) -> int:
    """The answer's cap for a raw mail of at most `max_bytes` in base64 inside JSON."""
    return (max_bytes + 2) // 3 * 4 + JSON_OVERHEAD


def budget(max_bytes: int) -> int:
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes < 1:
        raise ValueError("ask for at least one byte")
    return max_bytes


async def listing(
    asking: Asking, before: Cursor | None, limit: int, *, query: str | None = None
) -> Listing:
    params: dict[str, str] = {"labelIds": "INBOX", "maxResults": str(limit)}
    if query is not None:
        params["q"] = query
    if before is not None:
        params["pageToken"] = remote_ids.gmail_page(before)
    answer = await asking.get("messages", params, LIST_BYTES, allow=(400,))
    if answer.status == 400:
        raise MailFailed(provider.CURSOR_STALE if before is not None else provider.PROTOCOL)
    ids, following = mapping.ids_of(mapping.json_object(answer.body))
    items = await heads(asking, ids[:limit])
    return Listing(items, _cursor(following))


def _cursor(token: str | None) -> Cursor | None:
    if token is None:
        return None
    try:
        return remote_ids.gmail_page_cursor(token)
    except ValueError:
        raise mapping.Unreadable() from None


def search_query(text: str, now: datetime) -> str:
    return f"{mapping.phrase(text)} {mapping.after(now - timedelta(days=SEARCH_DAYS))}"


async def heads(asking: Asking, ids: list[str]) -> list[Listed]:
    return await asking.each(ids, lambda message_id: head(asking, message_id))


async def head(asking: Asking, message_id: str) -> Listed | None:
    params = {"format": "metadata", "metadataHeaders": list(mapping.LISTED)}
    try:
        answer = await asking.get(f"messages/{message_id}", params, HEAD_BYTES, allow=(404,))
    except MailFailed as failed:
        if failed.code != provider.TOO_LARGE:
            raise
        return await _bare(asking, message_id)
    if answer.status == 404:
        return None
    return mapping.listed(mapping.json_object(answer.body))


async def _bare(asking: Asking, message_id: str) -> Listed | None:
    answer = await _minimal(asking, message_id)
    if answer is None:
        return None
    seen = mapping.described(mapping.json_object(answer.body))
    return Listed(seen.remote_id, read_head(b"\r\n"), seen.size, seen.seen, seen.date)


async def _minimal(asking: Asking, message_id: str) -> Answer | None:
    params = {"format": "minimal"}
    answer = await asking.get(f"messages/{message_id}", params, MINIMAL_BYTES, allow=(404,))
    return None if answer.status == 404 else answer


async def fetch_text(asking: Asking, remote_id: str, max_bytes: int) -> Fetched:
    message_id = remote_ids.gmail(remote_id)
    head, estimate, thread = await _head_and_size(asking, message_id)
    if estimate <= max_bytes:
        raw = await _raw(asking, message_id, max_bytes)
        if raw is not None:
            if len(raw) <= max_bytes:
                return Fetched(raw, True, len(raw), thread)
            return Fetched(raw[:max_bytes], False, len(raw), thread)
    return Fetched(head[:max_bytes], False, max(estimate, max_bytes + 1), thread)


async def _head_and_size(asking: Asking, message_id: str) -> tuple[bytes, int, str | None]:
    """The mail's head (as lines), Google's size estimate and the mail's thread; a head
    beyond `FULL_HEAD_BYTES` is left out (`format=minimal`, as a list does)."""
    params = {"format": "metadata"}
    try:
        answer = await asking.get(f"messages/{message_id}", params, FULL_HEAD_BYTES, allow=(404,))
    except MailFailed as failed:
        if failed.code != provider.TOO_LARGE:
            raise
        bare = await _minimal(asking, message_id)
        if bare is None:
            raise Missing() from None
        data = mapping.json_object(bare.body)
        return b"", mapping.described(data).size, mapping.thread_of(data)
    if answer.status == 404:
        raise Missing()
    data = mapping.json_object(answer.body)
    return mapping.head_of(data), mapping.described(data).size, mapping.thread_of(data)


async def fetch_to(asking: Asking, remote_id: str, file: IO[bytes], max_bytes: int) -> int:
    message_id = remote_ids.gmail(remote_id)
    answer = await _minimal(asking, message_id)
    if answer is None:
        raise Missing()
    if mapping.described(mapping.json_object(answer.body)).size > max_bytes:
        raise MailFailed(provider.TOO_LARGE)
    found = await _encoded(asking, message_id, max_bytes)
    if found is None:
        raise MailFailed(provider.TOO_LARGE)
    body, span = found
    if raw_answer.decoded_length(span) > max_bytes:
        raise MailFailed(provider.TOO_LARGE)
    return await asyncio.to_thread(raw_answer.spool, body, span, file)


async def _raw(asking: Asking, message_id: str, max_bytes: int) -> bytes | None:
    found = await _encoded(asking, message_id, max_bytes)
    return None if found is None else await asyncio.to_thread(raw_answer.decode, *found)


async def _encoded(
    asking: Asking, message_id: str, max_bytes: int
) -> tuple[bytes, raw_answer.Span] | None:
    """The `format=raw` answer and where its mail lies in it (found in a thread); None
    when the answer is beyond its cap."""
    try:
        answer = await asking.get(
            f"messages/{message_id}", {"format": "raw"}, raw_cap(max_bytes), allow=(404,)
        )
    except MailFailed as failed:
        if failed.code == provider.TOO_LARGE:
            return None
        raise
    if answer.status == 404:
        raise Missing()
    span = await asyncio.to_thread(raw_answer.span_of, answer.body)
    return answer.body, span
