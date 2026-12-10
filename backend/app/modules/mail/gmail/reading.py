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
  `format=raw` only when the estimate is within the budget (decision 13), else the
  head alone, cut to the budget, `complete` False. A raw answer beyond its cap (the
  estimate was low) is the head too.
- `fetch_to`: `format=minimal` first: an estimate beyond `max_bytes` is
  `mail.too_large` before the mail is asked for; then `format=raw`, decoded in slices
  into the file, its decoded length judged before a byte is written. Gmail answers the
  raw mail inside JSON: the answer is held in memory, bounded by `raw_cap(max_bytes)`
  (≈ 4/3 of the cap); the file never holds more than `max_bytes`.
"""

import base64
import binascii
from datetime import datetime, timedelta
from typing import IO

from app.core.google_api import Answer
from app.modules.mail import provider, remote_ids
from app.modules.mail.gmail import mapping
from app.modules.mail.gmail.asking import Asking
from app.modules.mail.mime.headers import read_head
from app.modules.mail.provider import Cursor, Fetched, Listed, Listing, MailFailed, Missing

LIST_BYTES = 64 * 1024
HEAD_BYTES = 256 * 1024
FULL_HEAD_BYTES = 1024 * 1024
MINIMAL_BYTES = 16 * 1024
JSON_OVERHEAD = 64 * 1024
SLICE = 4 * 1024 * 1024  # base64 characters decoded at once (a multiple of 4)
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
    params = {"format": "metadata"}
    answer = await asking.get(f"messages/{message_id}", params, FULL_HEAD_BYTES, allow=(404,))
    if answer.status == 404:
        raise Missing()
    data = mapping.json_object(answer.body)
    estimate = mapping.described(data).size
    if estimate <= max_bytes:
        raw = await _raw(asking, message_id, max_bytes)
        if raw is not None:
            if len(raw) <= max_bytes:
                return Fetched(raw, True, len(raw))
            return Fetched(raw[:max_bytes], False, len(raw))
    return Fetched(mapping.head_of(data)[:max_bytes], False, max(estimate, max_bytes + 1))


async def fetch_to(asking: Asking, remote_id: str, file: IO[bytes], max_bytes: int) -> int:
    message_id = remote_ids.gmail(remote_id)
    answer = await _minimal(asking, message_id)
    if answer is None:
        raise Missing()
    if mapping.described(mapping.json_object(answer.body)).size > max_bytes:
        raise MailFailed(provider.TOO_LARGE)
    encoded = await _encoded(asking, message_id, max_bytes)
    if encoded is None:
        raise MailFailed(provider.TOO_LARGE)
    if _decoded_length(encoded) > max_bytes:
        raise MailFailed(provider.TOO_LARGE)
    written = 0
    for start in range(0, len(encoded), SLICE):
        piece = _decode(encoded[start : start + SLICE])
        file.write(piece)
        written += len(piece)
    return written


async def _raw(asking: Asking, message_id: str, max_bytes: int) -> bytes | None:
    encoded = await _encoded(asking, message_id, max_bytes)
    return None if encoded is None else _decode(encoded)


async def _encoded(asking: Asking, message_id: str, max_bytes: int) -> str | None:
    """The mail's base64url text, padded; None when the answer is beyond its cap."""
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
    raw = mapping.json_object(answer.body).get("raw")
    if not isinstance(raw, str) or not raw.isascii():
        raise mapping.Unreadable()
    return raw + "=" * (-len(raw) % 4)


def _decoded_length(encoded: str) -> int:
    return len(encoded) // 4 * 3 - (len(encoded) - len(encoded.rstrip("=")))


def _decode(encoded: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(encoded)
    except (binascii.Error, ValueError):
        raise mapping.Unreadable() from None
