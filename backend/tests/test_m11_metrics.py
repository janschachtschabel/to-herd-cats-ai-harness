"""The metrics of M11 task 21 (spec 12.3): every one is counted where it happens, its
labels are fixed words only (an operation, an outcome, a state), never a file's name, a
host, an address or an id (I1); and every alert names metrics the code exports."""

import asyncio
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.modules.drive import metrics as drive_metrics
from app.modules.drive.client import DriveClient, FileUnavailable
from app.modules.drive.gauges import drive_gauges, update_drive_gauges
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.mail import metrics as mail_metrics
from app.modules.mail.gate import Gate
from app.modules.mail.mime_bounded import MailBusy
from app.modules.users.models import User
from app.worker import due
from scripts.check_alert_metrics import exported_names
from tests.factories_drive import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_stub,
    fixed_access,
    oauth_stub,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_drive_stub import DriveStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]

SECRET_NAME = "Geheimplan Übernahme Q4.docx"


def _value(name: str, **labels: str) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def _labels_of(name: str) -> Iterator[dict[str, str]]:
    for family in REGISTRY.collect():
        for sample in family.samples:
            if sample.name == name:
                yield sample.labels


def test_every_m11_metric_is_exported() -> None:
    names = exported_names()
    assert {
        "herd_drive_calls_total",
        "herd_drive_accounts",
        "herd_mail_gate_waiting",
        "herd_mail_provider_calls_total",
        "herd_mail_parse_total",
        "herd_mail_sends_total",
        "herd_mail_intake_total",
        "herd_mailboxes",
        "herd_mail_poll_lag_seconds",
    } <= names


def test_the_rare_outcomes_an_alert_watches_exist_from_the_start() -> None:
    """`increase()` sees nothing of a series born at 1: the outcomes the alerts watch
    are there at 0 before the first one happens."""
    assert REGISTRY.get_sample_value("herd_mail_sends_total", {"outcome": "unknown"}) is not None
    assert REGISTRY.get_sample_value("herd_mail_intake_total", {"outcome": "skipped"}) is not None


def test_labels_take_fixed_words_only() -> None:
    with pytest.raises(AssertionError):
        drive_metrics.call("files.get " + SECRET_NAME, "ok")
    assert drive_metrics.outcome_of("google.http_503") == "http_5xx"
    assert drive_metrics.outcome_of("google.http_418") == "http_4xx"
    assert drive_metrics.outcome_of("google.timeout") == "timeout"
    assert drive_metrics.outcome_of("anything " + SECRET_NAME) == "failed"


async def test_drive_calls_are_counted_by_operation_and_outcome(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("fileB222", SECRET_NAME, content=b"Plan")
    access, _ = fixed_access(drive_egress)
    client = DriveClient(access, base=drive_egress.base)
    ok = _value("herd_drive_calls_total", op="get", outcome="ok")
    missing = _value("herd_drive_calls_total", op="get", outcome="missing")
    downloads = _value("herd_drive_calls_total", op="download", outcome="ok")

    found = await client.get("fileB222")
    assert found is not None
    assert await client.get("unknown1") is None
    assert await client.download(found, 1024) == b"Plan"
    with pytest.raises(FileUnavailable):
        await client.children("unknown1", None)

    assert _value("herd_drive_calls_total", op="get", outcome="ok") == ok + 1
    assert _value("herd_drive_calls_total", op="get", outcome="missing") == missing + 1
    assert _value("herd_drive_calls_total", op="download", outcome="ok") == downloads + 1
    assert _value("herd_drive_calls_total", op="list", outcome="missing") >= 1

    failed = _value("herd_drive_calls_total", op="get", outcome="http_5xx")
    state.fail(500)
    with pytest.raises(Exception):  # noqa: B017 -- the code is the client's affair
        await client.get("fileB222")
    assert _value("herd_drive_calls_total", op="get", outcome="http_5xx") == failed + 1
    for labels in _labels_of("herd_drive_calls_total"):
        assert SECRET_NAME not in str(labels) and "fileB222" not in str(labels)


async def test_the_drive_accounts_gauge_reads_shown_states(
    session: AsyncSession, member: User
) -> None:
    rows = [
        DriveAccount(org_id=member.org_id, owner_id=member.id, state=AccountState.ACTIVE),
        DriveAccount(org_id=member.org_id, owner_id=member.id, state=AccountState.ACTIVE),
    ]
    session.add_all(rows)
    await session.flush()
    # both have no connector: they read as needs_reconnect (`shown_state`)
    await update_drive_gauges(session)
    before = _value("herd_drive_accounts", state="needs_reconnect")
    assert before >= 2
    await session.execute(
        update(DriveAccount)
        .where(DriveAccount.id == rows[0].id)
        .values(state=AccountState.PAUSED, pause_code="switch_off")
    )
    await update_drive_gauges(session)
    assert _value("herd_drive_accounts", state="needs_reconnect") == before - 1
    assert _value("herd_drive_accounts", state="paused") >= 1
    assert drive_gauges().accounts is not None


async def test_the_due_loop_reads_the_drive_gauges(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[object] = []

    async def noted(session: AsyncSession) -> None:
        seen.append(session)

    monkeypatch.setattr(due, "update_drive_gauges", noted)
    loop = due.DueLoop(real_db.database, clock=SettableClock(utcnow()))
    await loop.update_metrics()
    assert len(seen) == 1


async def test_the_mail_gate_counts_who_waits() -> None:
    gate = Gate(total=1, queue=2, wait=5.0)
    inside = asyncio.Event()
    leave = asyncio.Event()
    base = _value("herd_mail_gate_waiting")

    async def holder() -> None:
        async with gate.calling(uuid.uuid4(), None):
            inside.set()
            await leave.wait()

    async def waiter() -> None:
        async with gate.calling(uuid.uuid4(), None):
            pass

    first = asyncio.create_task(holder())
    await inside.wait()
    assert _value("herd_mail_gate_waiting") == base  # took its slot at once
    second = asyncio.create_task(waiter())
    for _ in range(5):
        await asyncio.sleep(0)
    assert _value("herd_mail_gate_waiting") == base + 1
    leave.set()
    await asyncio.gather(first, second)
    assert _value("herd_mail_gate_waiting") == base


async def test_a_wait_that_ends_busy_is_no_longer_counted() -> None:
    gate = Gate(total=1, queue=1, wait=0.05)
    inside = asyncio.Event()
    leave = asyncio.Event()
    base = _value("herd_mail_gate_waiting")

    async def holder() -> None:
        async with gate.calling(uuid.uuid4(), None):
            inside.set()
            await leave.wait()

    first = asyncio.create_task(holder())
    await inside.wait()
    with pytest.raises(MailBusy):
        async with gate.calling(uuid.uuid4(), None):
            pass
    assert _value("herd_mail_gate_waiting") == base
    leave.set()
    await first
    assert mail_metrics.GATE_WAITING is not None
