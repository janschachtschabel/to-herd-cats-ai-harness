"""The provider `imap` (plan M11 decision 11): IMAP to read, SMTP to send, through the
wire's guarded connections. Task 9a brings `check`; Task 9b listing, search, reading
and news (`imap_listing`, `imap_fetch`, `imap_news`), Task 9c sending and the sent
copy.

A call resolves and checks its hosts (`connection.reach`, the lookups in the wire's
threads), then does its work in one of them (`pool.run`): all of it within one
deadline, `call_seconds` (review R9a-4); each socket command within `command_seconds`.
Both are injected for tests (tenths of a second), never measured. Every id and cursor
is read in its fixed form (`remote_ids`), the search text, a page's `limit` and the
`max_bytes` asked for checked before anything is dialled (I11, review R9b-8): a
malformed one reaches no server. The connection's own bytes cover
the greeting and the sign-in (`SETUP_BYTES`); each command's answer then has its own
bound (`imap_fetch`)."""

import time
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import IO

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.egress import Network
from app.modules.mail import outgoing, remote_ids
from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.provider import (
    BUSY,
    TIMEOUT,
    Access,
    Cursor,
    Fetched,
    Listing,
    MailFailed,
    News,
    Part,
    SendRefused,
)
from app.modules.mail.wire import (
    connection,
    imap_append,
    imap_fetch,
    imap_listing,
    imap_news,
    pool,
    smtp_send,
)
from app.modules.mail.wire.connection import CALL_SECONDS, COMMAND_SECONDS, Reached
from app.modules.mail.wire.imap_session import CHECK_BYTES, BoundedIMAP4, examine_inbox
from app.modules.mail.wire.pool import Line

SETUP_BYTES = CHECK_BYTES  # no literal of the greeting or sign-in is larger


class ImapProvider:
    def __init__(
        self,
        *,
        network: Network | None = None,
        call_seconds: float = CALL_SECONDS,
        command_seconds: float = COMMAND_SECONDS,
        clock: Clock = SYSTEM_CLOCK,
    ) -> None:
        self.network = network
        self.call_seconds = call_seconds
        self.command_seconds = command_seconds
        self.clock = clock

    async def _reach(self, access: Access, part: Part, end: float | None = None) -> Reached:
        """`part`'s host resolved and checked before `end` (`time.monotonic`; None: a
        call of its own begins now)."""
        if end is None:
            end = time.monotonic() + self.call_seconds
        left = end - time.monotonic()
        if left <= 0:
            raise MailFailed(TIMEOUT, part=part)
        seconds = min(self.command_seconds, left)
        return await connection.reach(access, part, network=self.network, seconds=seconds)

    async def check(self, access: Access) -> None:
        """Sign in to IMAP and look at the inbox (`EXAMINE INBOX`), then sign in to
        SMTP and say goodbye: one call, one deadline."""
        end = time.monotonic() + self.call_seconds
        imap_at = await self._reach(access, "imap", end)
        smtp_at = await self._reach(access, "smtp", end)
        seconds = self.command_seconds

        def work(line: Line) -> None:
            with connection.imap(
                imap_at, line, max_bytes=CHECK_BYTES, command_seconds=seconds
            ) as c:
                examine_inbox(c)
            with connection.smtp(smtp_at, line, max_bytes=CHECK_BYTES, command_seconds=seconds):
                pass

        await pool.run(work, deadline=end - time.monotonic())

    async def _reading[T](self, access: Access, work: Callable[[BoundedIMAP4], T]) -> T:
        """One IMAP call within one deadline: signed in, `work` on the client, logged
        out."""
        end = time.monotonic() + self.call_seconds
        imap_at = await self._reach(access, "imap", end)
        seconds = self.command_seconds

        def run(line: Line) -> T:
            with connection.imap(
                imap_at, line, max_bytes=SETUP_BYTES, command_seconds=seconds
            ) as client:
                return work(client)

        return await pool.run(run, deadline=end - time.monotonic())

    async def list_inbox(self, access: Access, before: Cursor | None, limit: int) -> Listing:
        at = remote_ids.imap_cursor(before) if before is not None else None
        imap_listing.page_limit(limit)
        return await self._reading(access, lambda c: imap_listing.listing(c, at, limit))

    async def search(self, access: Access, text: str, before: Cursor | None, limit: int) -> Listing:
        words = remote_ids.search_text(text)
        at = remote_ids.imap_cursor(before) if before is not None else None
        imap_listing.page_limit(limit)
        today = self.clock.now().date()
        return await self._reading(
            access, lambda c: imap_listing.searching(c, words, at, limit, today)
        )

    async def fetch_text(self, access: Access, remote_id: str, max_bytes: int) -> Fetched:
        remote = remote_ids.imap(remote_id)
        if max_bytes < 1:
            raise ValueError("ask for at least one byte")
        return await self._reading(access, lambda c: imap_fetch.text(c, remote, max_bytes))

    async def fetch_to(
        self, access: Access, remote_id: str, file: IO[bytes], max_bytes: int
    ) -> int:
        remote = remote_ids.imap(remote_id)
        if max_bytes < 1:
            raise ValueError("allow at least one byte")
        return await self._reading(access, lambda c: imap_fetch.spool(c, remote, file, max_bytes))

    async def news(self, access: Access, since: Cursor | None, floor: datetime) -> News:
        at = remote_ids.imap_news_cursor(since) if since is not None else None
        return await self._reading(access, lambda c: imap_news.news(c, at, floor))

    async def send(
        self, access: Access, raw: bytes, recipients: Sequence[str], *, thread: str | None
    ) -> None:
        """`raw` to every one of `recipients` or to nobody, from the mailbox's own
        address (`smtp_send`); `thread` is Gmail's, unused here. A refusal before the
        server took the text is `SendRefused`; a loss after the text began to go out
        `SendUnknown`; the wire's threads all taken (`MailBusy`, nothing dialled)
        `SendRefused(mail.busy)` (review R9c-3)."""
        sender, checked = smtp_send.envelope(access, raw, recipients)
        text = smtp_send.text_of(raw)
        end = time.monotonic() + self.call_seconds
        try:
            smtp_at = await self._reach(access, "smtp", end)
        except MailFailed as exc:
            failure: MailFailed | None = SendRefused(exc.code, part="smtp")
        except MailBusy:
            failure = SendRefused(BUSY, part="smtp")
        else:
            failure = await self._sending(smtp_at, sender, checked, text, end)
        if failure is not None:
            raise failure

    async def _sending(
        self, smtp_at: Reached, sender: str, recipients: list[str], text: bytes, end: float
    ) -> MailFailed | None:
        progress = smtp_send.Progress()
        seconds = self.command_seconds

        def work(line: Line) -> None:
            with connection.smtp(
                smtp_at, line, max_bytes=smtp_send.SEND_BYTES, command_seconds=seconds
            ) as client:
                smtp_send.transmit(client, sender, recipients, text, progress)

        try:
            await pool.run(work, deadline=end - time.monotonic())
        except MailFailed as exc:
            return smtp_send.outcome(progress, exc)
        except MailBusy:  # never admitted: nothing was dialled
            return SendRefused(BUSY, part="smtp")
        return smtp_send.outcome(progress, None)

    async def file_sent(self, access: Access, raw: bytes) -> bool:
        """A copy of `raw` in the folder the server marks `\\Sent` (`imap_append`);
        False without one."""
        message = outgoing.crlf(outgoing.checked_raw(raw))
        return await self._reading(access, lambda c: imap_append.file_sent(c, message))
