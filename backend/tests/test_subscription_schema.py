"""The checks the subscriptions widen (plan M10 task 8b, decision 7): the migration
replaces `ck_notification_reason`, `ck_notification_target` and
`ck_calendar_event_organizer_type` with wider ones (`contract_of` the released
revision). Every row valid before stays valid: each reason the previous head knew
with every combination of set and unset target columns is judged by the old
conditions (as the migration names them) and by what the database holds now."""

import importlib.util
import itertools
from pathlib import Path
from types import ModuleType

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from scripts.check_migrations import ALEMBIC, check, load
from tests.support.releases import V1_0_0, V1_1_0

VERSIONS = ALEMBIC / "versions"
TARGETS = (
    "message_id",
    "conversation_id",
    "proposal_id",
    "skill_proposal_id",
    "space_id",
    "automation_id",
    "account_id",
    "calendar_event_id",
)


def _module(name: str) -> ModuleType:
    (path,) = [p for p in VERSIONS.glob(f"*_{name}.py")]
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def _check(session: AsyncSession, name: str) -> str:
    found = await session.scalar(
        text("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = :name"),
        {"name": name},
    )
    assert isinstance(found, str) and found.startswith("CHECK ")
    return found.removeprefix("CHECK ")


async def _holds(session: AsyncSession, condition: str, row: str, **values: str) -> bool:
    stmt = text(f"SELECT ({condition}) FROM ({row}) AS r")
    return bool((await session.execute(stmt, values)).scalar_one())


async def test_the_widened_checks_accept_every_earlier_row(session: AsyncSession) -> None:
    mine, attendees = _module("m10_subscriptions"), _module("m10_attendees")
    assert mine.BEFORE_TARGET == attendees.TARGET
    assert mine.BEFORE_REASONS == attendees.REASONS
    reason_now = await _check(session, "ck_notification_reason")
    target_now = await _check(session, "ck_notification_target")
    reasons = [
        r.strip(" '")
        for r in mine.BEFORE_REASONS.removeprefix("reason IN (").rstrip(")").split(",")
    ]
    assert len(reasons) == 18
    judged = 0
    for reason in [*reasons, "calendar_paused"]:
        for bits in itertools.product((False, True), repeat=len(TARGETS) + 1):
            values = ", ".join(
                f"{'gen_random_uuid()' if bit else 'NULL::uuid'} AS {name}"
                for name, bit in zip((*TARGETS, "calendar_subscription_id"), bits, strict=True)
            )
            row = (
                f"SELECT CAST(:reason AS text) AS reason, NULL::uuid AS calendar_account_id,"
                f" NULL::uuid AS event_proposal_id, NULL::uuid AS drive_account_id, NULL::uuid AS mailbox_id, NULL::uuid AS page_id, {values}"
            )
            before = bits[-1] is False and await _holds(
                session, f"({mine.BEFORE_REASONS}) AND ({mine.BEFORE_TARGET})", row, reason=reason
            )
            after = await _holds(session, f"({reason_now}) AND ({target_now})", row, reason=reason)
            if before:
                judged += 1
                assert after, (reason, bits)
            if bits[-1] and after:  # the new target stands alone
                assert not any(bits[:-1]), (reason, bits)
    assert judged > 18
    only_subscription = ", ".join(
        [
            *(f"NULL::uuid AS {name}" for name in TARGETS),
            "gen_random_uuid() AS calendar_subscription_id",
            "NULL::uuid AS calendar_account_id",
            "NULL::uuid AS event_proposal_id",
            "NULL::uuid AS drive_account_id",
            "NULL::uuid AS mailbox_id",
            "NULL::uuid AS page_id",
        ]
    )
    row = f"SELECT CAST(:reason AS text) AS reason, {only_subscription}"
    assert await _holds(
        session, f"({reason_now}) AND ({target_now})", row, reason="calendar_paused"
    )
    organiser_now = await _check(session, "ck_calendar_event_organizer_type")
    for kind in ("user", "agent", "system"):
        row = "SELECT CAST(:kind AS text) AS organizer_type"
        assert await _holds(session, organiser_now, row, kind=kind)
    assert not await _holds(session, organiser_now, row, kind="group")


def test_the_migration_contracts_only_checks_it_widens() -> None:
    released = V1_0_0  # the release these migrations were written after
    assert check(VERSIONS, released, until=V1_1_0) == []
    revisions = {r.path.name: r for r in load(VERSIONS).values()}
    (mine,) = [r for name, r in revisions.items() if name.endswith("_m10_subscriptions.py")]
    assert mine.contract_of == released
    assert "only widens" in Path(mine.path).read_text()
