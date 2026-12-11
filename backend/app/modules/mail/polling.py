"""One poll of a team mailbox's intake (plan M11 decision 17, task 15b): the work of
`worker/mail_poll.MailPoll` for one claimed mailbox.

1. What the poll needs is copied in a short transaction (`poll_reading.to_poll`);
   nothing for a row changed since its claim (its lease goes back at once).
2. `provider.news(access, cursor, floor)` with no transaction open (I5), through the
   gate as the system, its outcome kept like the inbox's (`backoff.after_call`).
3. Of each batch: the mails the mailbox took already (by the head's Message-ID and
   remote id) are passed without being fetched; each other one is fetched
   (`fetch_text`, at most `HERD_MAIL_TEXT_FETCH_BYTES`) and read in the reader's child
   (`inbox.shown`: a mail too large or too costly is its head and a code), with no
   transaction; then written in one transaction (the row held at the lease and version
   the poll began with, else nothing) with a savepoint around `intake.take`.
4. The cursor moves only once a whole batch is worked: a poll cut short (its `SHARE`
   of 60 s, `PER_ROUND` mails, the lease's `MARGIN`, the hour's cap, a failed mail)
   reads the batch again next time and passes what it took (nothing is lost, nothing
   taken twice). A mail whose fetch or write failed is tried again; after
   `outcome.STUCK_TRIES` failed tries it is skipped and counted (`skipped`).

A failure of the poll itself is kept as its code (`outcome.failed`). In maintenance a
poll writes nothing more (asked before each write; its lease runs out). Codes and ids
only in logs and metrics (I1, I9)."""

import logging
import uuid
from collections.abc import Callable, Mapping
from contextlib import suppress
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import Clock
from app.core.config import Settings
from app.core.db import Database
from app.core.errors import AppError
from app.modules.mail import live as mail_live
from app.modules.mail import outcome
from app.modules.mail.models import Mailbox
from app.modules.mail.outcome import Held, held
from app.modules.mail.poll_reading import to_poll
from app.modules.mail.poll_work import ERROR, MARGIN, SHARE, Polled, Stop, Work
from app.modules.mail.provider import MailProvider

logger = logging.getLogger(__name__)


class Poll:
    def __init__(
        self,
        database: Database,
        *,
        clock: Clock,
        paused: Callable[[], bool],
        settings: Callable[[], Settings],
        providers: Mapping[str, MailProvider],
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.settings = settings
        self.providers = providers

    async def one(self, mailbox_id: uuid.UUID, until: datetime, version: int) -> list[str]:
        polled = Polled()
        began = self.clock.now()
        deadline = min(began + SHARE, until - MARGIN)
        async with self.database.session_factory() as session, session.begin():
            try:
                found = await to_poll(session, mailbox_id, version, began)
            except AppError as refused:  # an access the key cannot read
                found = None
                await self._failed_in(session, mailbox_id, until, version, refused.code, polled)
            else:
                if found is None:
                    await outcome.let_go(session, mailbox_id, until)
        if found is None:
            return polled.outcomes
        work = Work(self, found, mailbox_id, until, version, deadline, began, polled)
        try:
            await work.run()
        except Stop:
            pass
        except Exception as exc:
            logger.warning(
                ERROR, extra={"mailbox_id": str(mailbox_id), "error": type(exc).__name__}
            )
            with suppress(Stop):
                await work.write(lambda s, row: self.fail(s, row, ERROR, polled))
        return polled.outcomes

    @property
    def interval(self) -> timedelta:
        return timedelta(minutes=self.settings().mail_poll_minutes)

    async def fail(self, session: AsyncSession, row: Mailbox, code: str, polled: Polled) -> None:
        paused = await outcome.failed(session, row, code, self.clock.now(), self.interval)
        polled.outcomes.append("paused" if paused else "failed")
        logger.warning(  # ids and the code only, never an address or a server's text
            "mail.intake_poll_failed",
            extra={"mailbox_id": str(row.id), "outcome": polled.outcomes[-1], "code": code},
        )

    async def _failed_in(
        self,
        session: AsyncSession,
        mailbox_id: uuid.UUID,
        until: datetime,
        version: int,
        code: str,
        polled: Polled,
    ) -> None:
        state, row = await held(session, mailbox_id, until, version)
        if state is Held.OURS and row is not None:
            before = mail_live.shown(row)
            await self.fail(session, row, code, polled)
            await mail_live.if_shown_changed(session, row, before)
