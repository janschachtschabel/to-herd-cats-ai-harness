"""Reading a mailbox's inbox (plan M11 decisions 11 to 13, task 12): the reading half of
the plain view. Nothing of a mail is stored: every list, search and mail asks the
provider (decision 2).

- Every request is counted first: `LIMIT` (120) per person in `WINDOW` (10 minutes),
  `RateLimiter` key `long:mail:<principal>` at the wall time, else 429 `mail.limited`
  with `Retry-After`; then the mailbox is reached (`access.for_use` with `mail.read`:
  a personal one her own alone, a team one by the space's right now; anyone else 404
  `mailbox.not_found`), its backoff asked (`backoff.before_call`), and the request's
  transaction ends (`between`, `session.commit`): no transaction and no pooled
  connection is held while the provider answers (I5). Its outcome is written in a
  second short transaction (`backoff.after_call`).
- Each provider call passes the gate (`gate.calling`: 429 `mail.busy`, `Retry-After`)
  and is counted by provider, operation and outcome (`metrics.PROVIDER_CALLS`); the
  person's share is held across the reading child and a download's cut and scan too
  (`gate.person`, review M11 R12-2).
- Failures are codes (I9): a mail not there 404 `mail.not_found`, a mail too large or a
  search too broad 422, a list position of another UIDVALIDITY 409
  `mail.cursor_stale`, a provider asking to wait 503 `mail.throttled` with
  `Retry-After`, anything else 502 with the failure's code (`checking.MailUnavailable`,
  `details.part`; `inbox_answers.py`); a refusal of the credentials also turns the mailbox
  `needs_reconnect`.
- `list` and `search` (newest first, at most 50 a page) carry the provider's cursor
  sealed to the mailbox, the list and the search text (`cursors.py`).
- `read` fetches at most `HERD_MAIL_TEXT_FETCH_BYTES` of the mail and reads it in the
  reader's child (`read_for`, `shown`).
- `attachment`: `attachments.py`."""

import asyncio
import builtins
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import IO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.clock import SYSTEM_CLOCK, Clock, WallClock
from app.core.config import get_settings
from app.core.errors import RateLimited
from app.core.pagination import PageParams
from app.core.ratelimit import LONG, RateLimiter
from app.modules.mail import access, attachments, backoff, cursors, gate, metrics, remote_ids
from app.modules.mail.access import MailboxRef
from app.modules.mail.attachments import Download
from app.modules.mail.inbox_answers import answer
from app.modules.mail.mime import problems
from app.modules.mail.mime.reading import ReadMail, head_only
from app.modules.mail.mime_bounded import MailBusy, MailSettingsLike, MailTooCostly, read_bounded
from app.modules.mail.provider import (
    Access,
    Fetched,
    Listed,
    MailFailed,
)
from app.modules.mail.providers import provider_for

LIMIT = 120
WINDOW = timedelta(minutes=10)
LIMITED = "mail.limited"
LIMIT_CLOCK: Clock = WallClock()  # rate limits go by the wall time
CLOCK: Clock = SYSTEM_CLOCK  # the backoff's moments (tests set it)


@dataclass(frozen=True, slots=True)
class MailPage:
    items: list[Listed]
    next_cursor: str | None


@dataclass(frozen=True, slots=True)
class Opened:
    """A mailbox reached for reading: its plain values and its access."""

    ref: MailboxRef
    access: Access
    person_id: uuid.UUID
    began: datetime  # when the backoff was asked (`backoff.after_call(began=)`)


async def count(session: AsyncSession, actor: Actor) -> None:
    limiter = RateLimiter(session, limit=LIMIT, window=WINDOW)
    key = f"{LONG}mail:{actor.principal}"
    now = LIMIT_CLOCK.now()
    if await limiter.admit(key, now) is not None:
        return
    refused = RateLimited(code=LIMITED)
    refused.retry_after = await limiter.retry_after(key, now)
    raise refused


async def asking[T](
    ref: MailboxRef, person_id: uuid.UUID | None, op: str, call: Callable[[], Awaitable[T]]
) -> T:
    """`call` through the gate, counted; raises the provider's `MailFailed` (fresh: no
    library error comes along) or `MailBusy`."""
    try:
        async with gate.calling(ref.id, person_id):
            found = await call()
    except MailBusy:
        metrics.call(ref.kind, op, "busy")
        raise
    except MailFailed as failed:
        metrics.call(ref.kind, op, metrics.outcome_of(failed))
        raise failed.fresh() from None
    metrics.call(ref.kind, op, "ok")
    return found


async def shown(fetched: Fetched, settings: MailSettingsLike) -> ReadMail:
    """The fetched bytes as a mail: in the reader's child; a mail beyond
    `HERD_MAIL_MAX_BYTES`, or one the child gives up on, by its head alone."""
    if fetched.size > settings.mail_max_bytes:
        metrics.parsed("head")
        return await asyncio.to_thread(head_only, fetched.raw, problems.TOO_LARGE)
    try:
        mail = await read_bounded(fetched.raw, settings, complete=fetched.complete)
    except MailBusy:
        metrics.parsed("busy")
        raise
    except MailTooCostly as refused:
        metrics.parsed("too_costly")
        return await asyncio.to_thread(head_only, fetched.raw, refused.code)
    metrics.parsed("partial" if mail.problems else "read")
    return mail


async def read_for(
    ref: MailboxRef, access: Access, remote_id: str, *, person_id: uuid.UUID | None = None
) -> ReadMail:
    """One mail, with no session (tasks 14, 15b and 18): at most
    `HERD_MAIL_TEXT_FETCH_BYTES` of it fetched, read in the child. `person_id` is the
    asking person (the gate's share), None for the system. Raises `MailFailed`."""
    settings = get_settings()
    remote_id = remote_ids.of_kind(ref.kind, remote_id)
    provider = provider_for(ref.kind)
    budget = settings.mail_text_fetch_bytes
    async with gate.person(person_id):  # her share covers the child too (R12-2)
        fetched = await asking(
            ref, person_id, "fetch_text", lambda: provider.fetch_text(access, remote_id, budget)
        )
        return await shown(fetched, settings)


class InboxService:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit

    async def list(self, actor: Actor, mailbox_id: uuid.UUID, params: PageParams) -> MailPage:
        before = self._cursor(mailbox_id, cursors.INBOX, "", params.cursor)
        limit = min(params.limit, 50)
        opened = await self.open(actor, mailbox_id)
        provider = provider_for(opened.ref.kind)
        listing = await self.call(
            opened, "list", lambda: provider.list_inbox(opened.access, before, limit)
        )
        return self._page(mailbox_id, cursors.INBOX, "", listing.items, listing.next)

    async def search(
        self, actor: Actor, mailbox_id: uuid.UUID, q: str, params: PageParams
    ) -> MailPage:
        text = remote_ids.search_text(q)
        before = self._cursor(mailbox_id, cursors.SEARCH, text, params.cursor)
        limit = min(params.limit, 50)
        opened = await self.open(actor, mailbox_id)
        provider = provider_for(opened.ref.kind)
        listing = await self.call(
            opened, "search", lambda: provider.search(opened.access, text, before, limit)
        )
        return self._page(mailbox_id, cursors.SEARCH, text, listing.items, listing.next)

    async def read(self, actor: Actor, mailbox_id: uuid.UUID, remote_id: str) -> ReadMail:
        return (await self.read_threaded(actor, mailbox_id, remote_id))[0]

    async def read_threaded(
        self, actor: Actor, mailbox_id: uuid.UUID, remote_id: str
    ) -> tuple[ReadMail, str | None]:
        """`read`, with the mail's Gmail thread (a reply goes into it, task 13)."""
        opened = await self.open(actor, mailbox_id)
        remote_id = remote_ids.of_kind(opened.ref.kind, remote_id)
        provider = provider_for(opened.ref.kind)
        settings = get_settings()
        budget = settings.mail_text_fetch_bytes
        async with gate.person(opened.person_id):  # her share covers the child (R12-2)
            fetched = await self.call(
                opened, "fetch_text", lambda: provider.fetch_text(opened.access, remote_id, budget)
            )
            return await shown(fetched, settings), fetched.thread

    async def attachment(
        self, actor: Actor, mailbox_id: uuid.UUID, remote_id: str, index: int
    ) -> Download:
        """One of the attachments the mail's view lists (`attachments.download`); the
        person's share is held until it is cut and scanned, one of her two open
        downloads until its stream ends (`Download.release`, review M11 R12-2)."""
        opened = await self.open(actor, mailbox_id)
        remote_id = remote_ids.of_kind(opened.ref.kind, remote_id)
        slot = gate.gate().download(opened.person_id)
        try:
            async with gate.person(opened.person_id):
                found = await self._attachment(opened, remote_id, index)
        except BaseException:
            slot.release()
            raise
        found.release = slot.release
        return found

    async def _attachment(self, opened: Opened, remote_id: str, index: int) -> Download:
        """The mail as its view reads it first: one read whole within the text budget
        is cut from those bytes; of one read only in part, only an attachment the view
        lists is fetched whole and cut (else 404 `mail.attachment_not_found`, R12-3)."""
        provider = provider_for(opened.ref.kind)
        settings = get_settings()
        cap, budget = settings.mail_max_bytes, settings.mail_text_fetch_bytes
        fetched = await self.call(
            opened, "fetch_text", lambda: provider.fetch_text(opened.access, remote_id, budget)
        )
        if fetched.complete and fetched.size <= cap:
            return await attachments.download(attachments.writing(fetched.raw), index, settings)
        attachments.require_listed(await shown(fetched, settings), index)

        async def fetch_into(file: IO[bytes]) -> int:
            return await self.call(
                opened, "fetch_to", lambda: provider.fetch_to(opened.access, remote_id, file, cap)
            )

        return await attachments.download(fetch_into, index, settings)

    async def open(self, actor: Actor, mailbox_id: uuid.UUID) -> Opened:
        """Counted, reached, not backing off; then the transaction ends (I5)."""
        await count(self.session, actor)
        ref, given = await access.for_use(self.session, actor, mailbox_id, Action.MAIL_READ)
        began = CLOCK.now()
        await backoff.before_call(self.session, ref.id, began)
        await self.between()
        return Opened(ref, given, actor.principal.id, began)

    async def call[T](self, opened: Opened, op: str, call: Callable[[], Awaitable[T]]) -> T:
        """`asking`, its outcome written (`backoff.after_call`) in a short transaction
        of its own; a failure answered by its code."""
        ref = opened.ref
        try:
            found = await asking(ref, opened.person_id, op, call)
        except MailFailed as failed:
            await self._settle(opened, failed)
            raise answer(failed) from None
        await self._settle(opened, None)
        return found

    async def _settle(self, opened: Opened, failed: MailFailed | None) -> None:
        ref = opened.ref
        await backoff.after_call(
            self.session,
            ref.id,
            failed,
            CLOCK.now(),
            route_version=ref.route_version,
            began=opened.began,
        )
        await self.between()

    def _cursor(
        self, mailbox_id: uuid.UUID, kind: str, text: str, cursor: str | None
    ) -> str | None:
        return None if not cursor else cursors.decode(mailbox_id, kind, text, cursor)

    def _page(
        self,
        mailbox_id: uuid.UUID,
        kind: str,
        text: str,
        items: Sequence[Listed],
        following: str | None,
    ) -> MailPage:
        sealed = None if following is None else cursors.encode(mailbox_id, kind, text, following)
        return MailPage(builtins.list(items), sealed)
