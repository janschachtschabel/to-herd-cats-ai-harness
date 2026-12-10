"""The Gmail provider (plan M11 decision 11, task 10): `MailProvider` over the Gmail API
with the scopes `gmail.readonly` and `gmail.send` (no XOAUTH2 over IMAP), through
`core/google_api.call` (`asking.py`), never changing the mailbox: only reads and
`messages.send`.

- Every method is one call within `call_seconds` (30) in all, heads at most eight at
  a time (`asking.AT_ONCE`); ids, cursors, search texts, page sizes and budgets are
  checked before anything is asked (`remote_ids`, `provider.page_limit`, a
  `ValueError`, `InvalidRemoteId`, `InvalidCursor`, `InvalidSearch`).
- `check`: the label INBOX (`labels.get`); reading in `reading.py`, news in
  `news.py`, sending in `sending.py`. `file_sent` asks nothing and is True: Gmail
  files the sent copy itself (decision 15).
- The access is `Access.google` (`access.of_mailbox`: the mailbox's OAuth connector,
  renewed by its functions with no transaction open, I5).
"""

from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager
from datetime import datetime
from typing import IO

from app.core.clock import Clock, SystemClock
from app.modules.mail import remote_ids
from app.modules.mail.gmail import news as gmail_news
from app.modules.mail.gmail import reading, sending
from app.modules.mail.gmail.asking import AT_ONCE, Asking, asking
from app.modules.mail.provider import (
    Access,
    Cursor,
    Fetched,
    Listing,
    MailFailed,
    News,
    page_limit,
)

CALL_SECONDS = 30.0
LABEL_BYTES = 16_000


class GmailProvider:
    def __init__(
        self,
        *,
        call_seconds: float = CALL_SECONDS,
        at_once: int = AT_ONCE,
        clock: Clock | None = None,
    ) -> None:
        self.call_seconds = call_seconds
        self.at_once = at_once
        self.clock: Clock = clock or SystemClock()

    def _asking(self, access: Access) -> AbstractAsyncContextManager[Asking]:
        return asking(access, self.call_seconds, self.at_once)

    async def check(self, access: Access) -> None:
        async with self._asking(access) as calling:
            await calling.get("labels/INBOX", {"fields": "id"}, LABEL_BYTES)

    async def list_inbox(self, access: Access, before: Cursor | None, limit: int) -> Listing:
        if before is not None:
            remote_ids.gmail_page(before)
        limit = page_limit(limit)
        async with self._asking(access) as calling:
            return await reading.listing(calling, before, limit)

    async def search(self, access: Access, text: str, before: Cursor | None, limit: int) -> Listing:
        text = remote_ids.search_text(text)
        if before is not None:
            remote_ids.gmail_page(before)
        limit = page_limit(limit)
        query = reading.search_query(text, self.clock.now())
        async with self._asking(access) as calling:
            return await reading.listing(calling, before, limit, query=query)

    async def fetch_text(self, access: Access, remote_id: str, max_bytes: int) -> Fetched:
        remote_ids.gmail(remote_id)
        max_bytes = reading.budget(max_bytes)
        async with self._asking(access) as calling:
            return await reading.fetch_text(calling, remote_id, max_bytes)

    async def fetch_to(
        self, access: Access, remote_id: str, file: IO[bytes], max_bytes: int
    ) -> int:
        remote_ids.gmail(remote_id)
        max_bytes = reading.budget(max_bytes)
        async with self._asking(access) as calling:
            return await reading.fetch_to(calling, remote_id, file, max_bytes)

    async def news(self, access: Access, since: Cursor | None, floor: datetime) -> News:
        if since is not None:
            remote_ids.gmail_news_cursor(since)
        async with self._asking(access) as calling:
            return await gmail_news.news(calling, since, floor)

    async def send(
        self, access: Access, raw: bytes, recipients: Sequence[str], *, thread: str | None
    ) -> None:
        message, thread = sending.checked(access, raw, recipients, thread)
        failure: MailFailed | None = None
        try:
            async with self._asking(access) as calling:
                await sending.send(calling, message, thread)
        except MailFailed as failed:
            failure = sending.outcome(failed).fresh()
        if failure is not None:
            raise failure  # outside the handler: no context of a library error (I9)

    async def file_sent(self, access: Access, raw: bytes) -> bool:
        return True
