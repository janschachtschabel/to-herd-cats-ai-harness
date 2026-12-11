"""The SQL of a mailbox's backoff (`backoff.py`): one statement each, on the row alone,
never touching `version` (plan M11 decision 13)."""

import uuid
from datetime import datetime

from sqlalchemy import case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.models import INTAKE_LIMITED, Mailbox, MailboxState

_USABLE = (MailboxState.ACTIVE.value, MailboxState.FAILING.value)


class BackoffRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def not_before(self, mailbox_id: uuid.UUID) -> datetime | None:
        found: datetime | None = await self.session.scalar(
            select(Mailbox.not_before).where(Mailbox.id == mailbox_id)
        )
        return found

    async def reached(self, mailbox_id: uuid.UUID, began: datetime) -> None:
        """The provider answered a call begun at `began`: no timeouts in a row, nothing
        to wait for, and an active mailbox's last failure forgotten (only when something
        changes; never the intake's `mail.intake_limited`, which only its poll clears,
        review R15b-8). A wait or rest set while the call ran (`not_before` after `began`: the
        provider's wait or the third timeout of another call) stays, with the timeouts
        that led to it (review M11 R12-1): nothing new starts before it, so only a call
        begun before can answer meanwhile."""
        lifted = or_(Mailbox.not_before.is_(None), Mailbox.not_before <= began)
        forgotten = (
            (Mailbox.state == MailboxState.ACTIVE.value)
            & Mailbox.last_code.is_not(None)
            & (Mailbox.last_code != INTAKE_LIMITED)
        )
        await self.session.execute(
            update(Mailbox)
            .execution_options(synchronize_session=False)
            .where(
                Mailbox.id == mailbox_id,
                lifted,
                or_(Mailbox.timeouts != 0, Mailbox.not_before.is_not(None), forgotten),
            )
            .values(
                timeouts=0,
                not_before=None,
                last_code=case((forgotten, None), else_=Mailbox.last_code),
            )
        )

    async def timed_out(
        self, mailbox_id: uuid.UUID, code: str, *, in_a_row: int, until: datetime
    ) -> None:
        """One more timeout in a row; from the `in_a_row`th on, none before `until`."""
        await self.session.execute(
            update(Mailbox)
            .execution_options(synchronize_session=False)
            .where(Mailbox.id == mailbox_id)
            .values(
                timeouts=Mailbox.timeouts + 1,
                last_code=code,
                not_before=case(
                    (Mailbox.timeouts + 1 >= in_a_row, until), else_=Mailbox.not_before
                ),
            )
        )

    async def throttled(self, mailbox_id: uuid.UUID, code: str, until: datetime) -> None:
        """The provider asked to wait: none before `until` (a later wait already set
        stays)."""
        await self.session.execute(
            update(Mailbox)
            .execution_options(synchronize_session=False)
            .where(Mailbox.id == mailbox_id)
            .values(
                timeouts=0,
                last_code=code,
                not_before=func.greatest(func.coalesce(Mailbox.not_before, until), until),
            )
        )

    async def failed(
        self, mailbox_id: uuid.UUID, code: str, *, refused: bool, route_version: int
    ) -> uuid.UUID | None:
        """Another failure, its code kept; a refusal of the credentials turns a usable
        mailbox `needs_reconnect`, unless its route changed since the call began. The
        mailbox's organisation when it turned now (to tell its people), else None."""
        turned = None
        if refused:
            turned = await self.session.scalar(
                update(Mailbox)
                .execution_options(synchronize_session=False)
                .where(
                    Mailbox.id == mailbox_id,
                    Mailbox.state.in_(_USABLE),
                    Mailbox.route_version == route_version,
                )
                .values(state=MailboxState.NEEDS_RECONNECT.value)
                .returning(Mailbox.org_id)
            )
        await self.session.execute(
            update(Mailbox)
            .execution_options(synchronize_session=False)
            .where(Mailbox.id == mailbox_id)
            .values(timeouts=0, last_code=code)
        )
        return turned
