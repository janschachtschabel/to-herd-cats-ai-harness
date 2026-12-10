"""The intake of team mailboxes (plan M11 decision 17, task 15b): a loop of its own in
the worker, beside the due loop, which never calls the network (I5).

A round claims up to `MAIL_AT_ONCE` due mailboxes (`lease_repository.claim`: `SKIP
LOCKED`, leased for `LEASE`, committed at once; `Mailbox.due`: the intake on, a
space's, usable, its access there, the organisation's mail switch on, its time come,
no provider's wait running; only kinds this worker serves) and polls them at the same
time (`mail/polling.Poll.one`): each at most its `SHARE` of 60 s and `PER_ROUND`
mails, no new mail once the lease's end is `MARGIN` (2 minutes) away, every write held
to the lease and version it began with. What a poll made is counted after its writes
(`herd_mail_intake_total{outcome}`). In maintenance a round does nothing. Time from a
`Clock`. A round awaits all its polls, even when one raised; a round still waiting on a
host is cancelled when the worker stops (`round_loop.RoundLoop`). At most
`MAIL_AT_ONCE` + 1 database connections at a time, none while a server answers."""

import asyncio
import uuid
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.modules.calendars.lease_repository import claim
from app.modules.mail import metrics
from app.modules.mail.models import Mailbox
from app.modules.mail.polling import Poll
from app.modules.mail.provider import MailProvider
from app.modules.mail.providers import PROVIDERS
from app.modules.maintenance.cache import in_maintenance
from app.worker.round_loop import RoundLoop

MAIL_AT_ONCE = 8
LEASE = timedelta(minutes=10)
POLL_SECONDS = 15.0


class MailPoll(RoundLoop):
    poll_seconds = POLL_SECONDS
    failed_event = "mail.intake_round_failed"

    def __init__(
        self,
        database: Database,
        *,
        clock: Clock = SYSTEM_CLOCK,
        paused: Callable[[], bool] = in_maintenance,
        settings: Callable[[], Settings] = get_settings,
        providers: Mapping[str, MailProvider] = PROVIDERS,
    ) -> None:
        self.database = database
        self.clock = clock
        self.paused = paused
        self.providers = providers
        self.poll = Poll(
            database, clock=clock, paused=paused, settings=settings, providers=providers
        )

    async def round(self) -> bool:
        """Claim and poll due mailboxes; whether more may be due."""
        if self.paused():
            return False
        async with self.database.session_factory() as session, session.begin():
            claimed = await claim(
                session,
                Mailbox,
                now=self.clock.now(),
                lease=LEASE,
                limit=MAIL_AT_ONCE,
                among=Mailbox.kind.in_(list(self.providers)),
            )
        outcomes = await asyncio.gather(
            *(self.one(mid, until, version) for mid, until, version in claimed),
            return_exceptions=True,
        )
        errors = [o for o in outcomes if isinstance(o, BaseException)]
        for found in outcomes:
            if isinstance(found, list):
                for outcome in found:
                    metrics.took(outcome)
        if errors:  # the row heals when its lease runs out
            raise errors[0]
        return len(claimed) == MAIL_AT_ONCE

    async def one(self, mailbox_id: uuid.UUID, until: datetime, version: int) -> list[str]:
        return await self.poll.one(mailbox_id, until, version)
