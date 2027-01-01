"""The check the event proposals widen (plan M10 task 19, decision 7): the migration
replaces `ck_notification_target` with a wider one (`contract_of` the released
revision) that also admits a notification bound to an event proposal
(`event_proposal_id`) alone. Every row valid before stays valid: each reason with every
combination of set and unset target columns is judged by the old condition (as the
migration names it) and by what the database holds now."""

import itertools
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from scripts.check_migrations import check, load
from tests.support.releases import V1_0_0, V1_1_0
from tests.test_sync_notification_schema import TARGETS, VERSIONS, _check, _holds, _module

ALL = (*TARGETS, "calendar_account_id")


def _row(bits: tuple[bool, ...]) -> str:
    values = ", ".join(
        f"{'gen_random_uuid()' if bit else 'NULL::uuid'} AS {name}"
        for name, bit in zip((*ALL, "event_proposal_id"), bits, strict=True)
    )
    return f"SELECT CAST(:reason AS text) AS reason, NULL::uuid AS drive_account_id, NULL::uuid AS mailbox_id, NULL::uuid AS page_id, {values}"


async def test_the_widened_target_accepts_every_earlier_row_and_the_proposal_alone(
    session: AsyncSession,
) -> None:
    mine, before_mine = _module("m10_event_proposals"), _module("m10_sync_notifications")
    assert mine.BEFORE_TARGET == before_mine.TARGET
    reason_now = await _check(session, "ck_notification_reason")
    target_now = await _check(session, "ck_notification_target")
    judged = 0
    for reason in ("mention", "invitation", "calendar_sync", "event_proposal"):
        for bits in itertools.product((False, True), repeat=len(ALL) + 1):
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
    alone = _row((*(False for _ in ALL), True))
    assert await _holds(
        session, f"({reason_now}) AND ({target_now})", alone, reason="event_proposal"
    )


def test_the_migration_contracts_only_the_check_it_widens() -> None:
    released = V1_0_0  # the release these migrations were written after
    assert check(VERSIONS, released, until=V1_1_0) == []
    revisions = {r.path.name: r for r in load(VERSIONS).values()}
    (mine,) = [r for name, r in revisions.items() if name.endswith("_m10_event_proposals.py")]
    assert mine.contract_of == released
    assert mine.down == ("c3f7a9e1d5b8",)
    assert "only widens" in Path(mine.path).read_text()
