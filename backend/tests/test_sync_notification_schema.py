"""The check the sync notifications widen (plan M10 task 13c, decision 7): the
migration replaces `ck_notification_target` with a wider one (`contract_of` the
released revision) that also admits a notification bound to a linked calendar's
account (`calendar_account_id`) alone. Every row valid before stays valid: each
reason with every combination of set and unset target columns is judged by the old
condition (as the migration names it) and by what the database holds now."""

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
    "calendar_subscription_id",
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


def _row(bits: tuple[bool, ...]) -> str:
    values = ", ".join(
        f"{'gen_random_uuid()' if bit else 'NULL::uuid'} AS {name}"
        for name, bit in zip((*TARGETS, "calendar_account_id"), bits, strict=True)
    )
    later = "NULL::uuid AS event_proposal_id, NULL::uuid AS drive_account_id, NULL::uuid AS mailbox_id, NULL::uuid AS page_id"
    return f"SELECT CAST(:reason AS text) AS reason, {later}, {values}"


async def test_the_widened_target_accepts_every_earlier_row_and_the_account_alone(
    session: AsyncSession,
) -> None:
    mine, subscriptions = _module("m10_sync_notifications"), _module("m10_subscriptions")
    assert mine.BEFORE_TARGET == subscriptions.TARGET
    reason_now = await _check(session, "ck_notification_reason")
    target_now = await _check(session, "ck_notification_target")
    judged = 0
    for reason in ("mention", "invitation", "calendar_paused", "calendar_sync"):
        for bits in itertools.product((False, True), repeat=len(TARGETS) + 1):
            row = _row(bits)
            before = bits[-1] is False and await _holds(
                session, mine.BEFORE_TARGET, row, reason=reason
            )
            after = await _holds(session, target_now, row, reason=reason)
            if before:
                judged += 1
                assert after, (reason, bits)
            if bits[-1] and after:  # the new target stands alone
                assert not any(bits[:-1]), (reason, bits)
    assert judged > 4
    alone = _row((*(False for _ in TARGETS), True))
    assert await _holds(
        session, f"({reason_now}) AND ({target_now})", alone, reason="calendar_sync"
    )


def test_the_migration_contracts_only_the_check_it_widens() -> None:
    released = V1_0_0  # the release these migrations were written after
    assert check(VERSIONS, released, until=V1_1_0) == []
    revisions = {r.path.name: r for r in load(VERSIONS).values()}
    (mine,) = [r for name, r in revisions.items() if name.endswith("_m10_sync_notifications.py")]
    assert mine.contract_of == released
    assert mine.down == ("e3a7c9d1f5b2",)
    assert "only widens" in Path(mine.path).read_text()
