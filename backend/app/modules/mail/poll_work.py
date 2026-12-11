"""The rest of one poll of the intake after its copy (`polling.Poll.one`): the news,
the batch, each mail fetched, read and taken (plan M11 task 15b; the steps are
described in `polling.py`)."""

import inspect
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import backoff, intake, outcome, remote_ids
from app.modules.mail import live as mail_live
from app.modules.mail.inbox import asking, shown
from app.modules.mail.intake_repository import IntakeRepository
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.mime_bounded import MailBusy
from app.modules.mail.models import Mailbox
from app.modules.mail.outcome import Held, held
from app.modules.mail.poll_reading import ToPoll
from app.modules.mail.provider import PROTOCOL, TIMEOUT, Listed, MailFailed, News, Throttled
from app.modules.mail.ref_models import identity_hash

if TYPE_CHECKING:
    from app.modules.mail.polling import Poll

logger = logging.getLogger(__name__)

SHARE = timedelta(seconds=60)  # one mailbox's time in a round
MARGIN = timedelta(minutes=2)  # no new mail this close to the lease's end
PER_ROUND = 50  # mails fetched in one mailbox's round
NEWS_LIMIT = 50  # a full batch: more may wait
ERROR = "mail.intake_error"  # a failure of our own (logged with its class)
WROTE = frozenset({intake.Taken.TICKET, intake.Taken.ID_REUSED, intake.Taken.REPLY})
SKIPPED = "mail.intake_skipped"  # a mail tried out and passed (logged with ids)


@dataclass
class Polled:
    """The intake's outcomes of one poll (counted after the writes)."""

    outcomes: list[str] = field(default_factory=list)


class Stop(Exception):
    """The poll ends here (its outcome is written)."""


class Work:
    """The rest of one poll after its copy."""

    def __init__(
        self,
        poll: "Poll",
        found: ToPoll,
        mailbox_id: uuid.UUID,
        until: datetime,
        version: int,
        deadline: datetime,
        began: datetime,
        polled: Polled,
    ) -> None:
        self.poll, self.found, self.polled = poll, found, polled
        self.mailbox_id, self.until, self.version = mailbox_id, until, version
        self.deadline, self.began = deadline, began
        self.provider = poll.providers[found.ref.kind]
        self.cursor = found.cursor
        self.fetched = 0
        self.fetched_ok = False  # a mail of this poll was fetched: the server answers
        self.skipped = set(found.skipped)  # of the open batch (R15b-7)

    async def write(self, step: Callable[[AsyncSession, Mailbox], object]) -> None:
        """`step` on the held row in one transaction; nothing when it is no longer this
        poll's or maintenance began."""
        if self.poll.paused():
            raise Stop
        async with self.poll.database.session_factory() as session, session.begin():
            state, row = await held(session, self.mailbox_id, self.until, self.version)
            stop = state is not Held.OURS or row is None
            if not stop and row is not None:
                before = mail_live.shown(row)
                result = step(session, row)
                if inspect.isawaitable(result):
                    await result
                await mail_live.if_shown_changed(session, row, before)  # R16-5
        if stop:  # after the commit: a changed row's lease is let go for good
            raise Stop

    async def run(self) -> None:
        while True:
            if self.poll.clock.now() >= self.deadline:
                await self.write(lambda s, row: outcome.more(row, self.poll.clock.now()))
                return
            news = await self._news()
            if not await self._batch(news.items):
                await self.write(lambda s, row: outcome.more(row, self.poll.clock.now()))
                return
            self.cursor = news.cursor
            whole = not remote_ids.news_under_way(news.cursor)
            if whole and len(news.items) < NEWS_LIMIT:
                await self.write(self._done)
                return
            await self.write(self._moved)

    def _moved(self, session: AsyncSession, row: Mailbox) -> None:
        outcome.moved(row, self.cursor)
        self.skipped.clear()

    def _done(self, session: AsyncSession, row: Mailbox) -> None:
        self._moved(session, row)
        row.last_polled_at = self.began
        outcome.succeeded(row, self.poll.clock.now(), self.poll.interval)

    async def _news(self) -> News:
        called = self.poll.clock.now()
        try:
            news = await asking(
                self.found.ref,
                None,
                "news",
                lambda: self.provider.news(self.found.access, self.cursor, self.found.floor),
            )
        except MailBusy:
            await self._busy()
            raise Stop from None
        except MailFailed as failed:
            error = failed
            await self.write(lambda s, row: self._call_failed(s, row, error, called))
            raise Stop from None
        await self.write(lambda s, row: self._answered(s, called))
        return news

    async def _answered(self, session: AsyncSession, called: datetime) -> None:
        ref = self.found.ref
        await backoff.after_call(
            session,
            ref.id,
            None,
            self.poll.clock.now(),
            route_version=ref.route_version,
            began=called,
        )

    async def _call_failed(
        self, session: AsyncSession, row: Mailbox, failed: MailFailed, called: datetime
    ) -> None:
        ref = self.found.ref
        now = self.poll.clock.now()
        await backoff.after_call(
            session, ref.id, failed, now, route_version=ref.route_version, began=called
        )
        await session.refresh(row)
        if isinstance(failed, Throttled):
            outcome.throttled(row, now)
            self.polled.outcomes.append("throttled")
            return
        await self.poll.fail(session, row, failed.code, self.polled)

    async def _busy(self) -> None:
        self.polled.outcomes.append("busy")
        await self.write(lambda s, row: outcome.released(row, self.poll.clock.now()))

    async def _batch(self, items: list[Listed]) -> bool:
        """Whether every mail of the batch was worked."""
        known = await self._known(items)
        for listed in items:
            if listed.remote_id in known:
                self.polled.outcomes.append(intake.Taken.DUPLICATE.value)
                continue
            if listed.remote_id in self.skipped:  # skipped already (counted then)
                continue
            if self._tried_out(listed):
                await self._skip(listed.remote_id)
                continue
            if self.fetched >= PER_ROUND or self.poll.clock.now() >= self.deadline:
                return False
            self.fetched += 1
            mail, raw = await self._fetch(listed)
            self.fetched_ok = True
            if not await self._take(listed, mail, raw):
                return False
        return True

    async def _skip(self, rid: str) -> None:
        """Skipped for good in this batch, a counted code and a log line (ids and the
        code only; decision 17)."""
        await self.write(lambda s, row: outcome.skip(row, rid))
        self.skipped.add(rid)
        self.polled.outcomes.append("skipped")
        logger.warning(
            "mail.intake_skipped", extra={"mailbox_id": str(self.mailbox_id), "code": SKIPPED}
        )

    def _tried_out(self, listed: Listed) -> bool:
        return (
            self.found.stuck_remote_id == listed.remote_id
            and self.found.stuck_tries >= outcome.STUCK_TRIES
        )

    async def _known(self, items: list[Listed]) -> set[str]:
        """The remote ids of the batch the mailbox took already (by their heads)."""
        if not items:
            return set()
        found: set[str] = set()
        ref = self.found.ref
        async with self.poll.database.session_factory() as session, session.begin():
            repo = IntakeRepository(session, self.found.org_id)
            for listed in items:
                digest = identity_hash(listed.head.message_id, listed.remote_id)
                taken = await repo.taken(ref.id, digest)
                if any(intake.same_mail(ref.kind, r, listed) for r in taken):
                    found.add(listed.remote_id)
        return found

    async def _fetch(self, listed: Listed) -> tuple[ReadMail, bytes]:
        settings = self.poll.settings()
        budget = settings.mail_text_fetch_bytes
        called = self.poll.clock.now()
        rid = listed.remote_id
        try:
            fetched = await asking(
                self.found.ref,
                None,
                "fetch_text",
                lambda: self.provider.fetch_text(self.found.access, rid, budget),
            )
            return await shown(fetched, settings), fetched.raw
        except MailBusy:
            await self._busy()
            raise Stop from None
        except MailFailed as failed:
            error = failed
            await self.write(lambda s, row: self._fetch_failed(s, row, error, called, rid))
            raise Stop from None

    async def _fetch_failed(
        self, session: AsyncSession, row: Mailbox, failed: MailFailed, called: datetime, rid: str
    ) -> None:
        """A try counts against the mail only when the failure is about it (review
        R15b-3): the provider answered that it is not there or too large, or it failed
        in passing (`mail.protocol`, `mail.timeout`) where another mail of this poll was
        fetched. Anything else is the mailbox's failure: never the mail's."""
        now = self.poll.clock.now()
        if failed.code in backoff.ANSWERED:  # tried again at once
            outcome.stuck(row, rid)
            await self._answered(session, called)
            outcome.more(row, now)
            return
        if failed.code in (PROTOCOL, TIMEOUT) and self.fetched_ok:
            outcome.stuck(row, rid)
            ref = self.found.ref
            await backoff.after_call(
                session, ref.id, failed, now, route_version=ref.route_version, began=called
            )
            outcome.more(row, now)
            return
        await self._call_failed(session, row, failed, called)

    async def _take(self, listed: Listed, mail: ReadMail, raw: bytes) -> bool:
        """Whether the poll goes on after this mail."""
        taken: list[intake.Taken] = []

        async def step(session: AsyncSession, row: Mailbox) -> None:
            now = self.poll.clock.now()
            try:
                async with session.begin_nested():
                    taken.append(await intake.take(session, row, mail, listed, raw=raw, now=now))
            except (SQLAlchemyError, ValueError) as refused:
                logger.warning(
                    "mail.intake_refused",
                    extra={"mailbox_id": str(row.id), "error": type(refused).__name__},
                )
                outcome.stuck(row, listed.remote_id)
                outcome.more(row, now)
                return
            if taken[0] is intake.Taken.LIMITED:
                interval = self.poll.interval
                await outcome.limited(session, row, now, interval, told=self.found.limited)
                return
            outcome.unstuck(row, listed.remote_id)
            if taken[0] in WROTE:
                outcome.wrote(row)

        await self.write(step)
        if not taken:
            raise Stop
        self.polled.outcomes.append(taken[0].value)
        if taken[0] is intake.Taken.LIMITED:
            raise Stop
        return True
