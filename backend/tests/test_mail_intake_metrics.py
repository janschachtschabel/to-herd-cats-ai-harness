"""Mail's gauges (plan M11 task 15b): mailboxes by state and the intake's poll lag, read
by the due loop; in maintenance the lag reads 0. The intake's counter carries its fixed
outcomes only."""

from datetime import timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.mail import metrics
from app.modules.mail.gauges import mail_gauges, update_mail_gauges
from app.modules.mail.models import Mailbox, MailboxState, PauseCode
from app.worker import due
from scripts.check_alert_metrics import exported_names
from tests.factories_mail_loop import Intake, intake
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock

__all__ = ["_mail_stubs", "intake", "mail_egress", "mail_stubs", "mailing", "secret_key"]
__all__ += ["taking"]


def _value(name: str, **labels: str) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def test_the_gauges_and_the_counter_are_exported_with_bounded_labels() -> None:
    names = exported_names()
    assert {"herd_mailboxes", "herd_mail_poll_lag_seconds", "herd_mail_intake"} <= names
    with pytest.raises(AssertionError):
        metrics.took("Anfrage von kundin@example.test")


async def test_the_gauges_read_states_and_the_oldest_due_mailbox(
    intake: Intake, session: AsyncSession
) -> None:
    now = intake.clock.now() + timedelta(minutes=7)
    await update_mail_gauges(session, now)
    assert _value("herd_mailboxes", state="active") >= 1
    assert _value("herd_mail_poll_lag_seconds") == 7 * 60  # due since it was switched on

    await session.execute(  # a running lease: a worker has it, nothing waits
        update(Mailbox)
        .where(Mailbox.id == intake.box_id)
        .values(leased_until=now + timedelta(minutes=5))
    )
    await update_mail_gauges(session, now)
    assert _value("herd_mail_poll_lag_seconds") == 0

    await session.execute(  # a provider's wait counts from its end
        update(Mailbox)
        .where(Mailbox.id == intake.box_id)
        .values(leased_until=None, not_before=now - timedelta(minutes=1))
    )
    await update_mail_gauges(session, now)
    assert _value("herd_mail_poll_lag_seconds") == 60

    before = _value("herd_mailboxes", state="paused")
    await session.execute(
        update(Mailbox)
        .where(Mailbox.id == intake.box_id)
        .values(state=MailboxState.PAUSED, pause_code=PauseCode.FAILURES)
    )
    await update_mail_gauges(session, now)
    assert _value("herd_mailboxes", state="paused") == before + 1
    assert _value("herd_mail_poll_lag_seconds") == 0  # a paused one is not due


async def test_the_due_loop_reads_the_mail_gauges(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[object] = []

    async def noted(session: AsyncSession, now: object) -> None:
        seen.append(now)

    monkeypatch.setattr(due, "update_mail_gauges", noted)
    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()))
    await loop.update_metrics()
    assert seen == [loop.clock.now()]


async def test_in_maintenance_the_intake_counts_as_not_late(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[object] = []

    async def noted(session: AsyncSession, now: object) -> None:
        asked.append(now)

    monkeypatch.setattr(due, "update_mail_gauges", noted)
    mail_gauges().poll_lag.set(1800)
    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()), paused=lambda: True)
    await loop.update_metrics()
    assert asked == []
    assert _value("herd_mail_poll_lag_seconds") == 0
