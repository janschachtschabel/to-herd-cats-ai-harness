"""The checks the mail in tickets widens (plan M11 task 15a, decision 18): the
migration replaces `ck_work_item_reporter_type` (adds `system`), `ck_message_kind`
(adds `mail`), `ck_message_author` (a mail message has no author, like a system
message), `ck_notification_reason` (adds `mail_paused`) and `ck_notification_target`
(also a notification bound to a mailbox alone), each `contract_of` the released
revision. Every row valid before stays valid."""

import io
import itertools
from contextlib import redirect_stdout
from pathlib import Path

from alembic import command
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.migrations import alembic_config
from scripts.check_migrations import check, load
from tests.support.releases import V1_0_0, V1_1_0
from tests.test_sync_notification_schema import TARGETS, VERSIONS, _check, _holds, _module

ALL = (*TARGETS, "calendar_account_id", "event_proposal_id", "drive_account_id")
KINDS = ("human", "system", "agent", "approval", "question", "mail")
AUTHORS = ("user", "system", "agent")


def _row(bits: tuple[bool, ...]) -> str:
    values = ", ".join(
        f"{'gen_random_uuid()' if bit else 'NULL::uuid'} AS {name}"
        for name, bit in zip((*ALL, "mailbox_id"), bits, strict=True)
    )
    return f"SELECT CAST(:reason AS text) AS reason, NULL::uuid AS page_id, {values}"


async def test_the_widened_notification_checks_accept_every_earlier_row_and_the_mailbox_alone(
    session: AsyncSession,
) -> None:
    mine, before_mine = _module("m11_mail_in_tickets"), _module("m11_drive_accounts")
    assert mine.BEFORE_TARGET == before_mine.TARGET
    assert mine.BEFORE_REASONS == before_mine.REASONS
    reason_now = await _check(session, "ck_notification_reason")
    target_now = await _check(session, "ck_notification_target")
    judged = 0
    for reason in ("mention", "drive_reconnect", "mail_paused"):
        for bits in itertools.product((False, True), repeat=len(ALL) + 1):
            row = _row(bits)
            before = bits[-1] is False and await _holds(
                session, mine.BEFORE_TARGET, row, reason=reason
            )
            after = await _holds(session, target_now, row, reason=reason)
            if before:
                judged += 1
                assert after, (reason, bits)
            if bits[-1] and after:
                assert not any(bits[:-1]), (reason, bits)
    assert judged > 4
    alone = _row((*(False for _ in ALL), True))
    assert await _holds(session, f"({reason_now}) AND ({target_now})", alone, reason="mail_paused")
    assert not await _holds(session, mine.BEFORE_REASONS, alone, reason="mail_paused")


async def test_the_widened_message_and_ticket_checks_keep_every_earlier_row(
    session: AsyncSession,
) -> None:
    mine = _module("m11_mail_in_tickets")
    kind_now = await _check(session, "ck_message_kind")
    author_now = await _check(session, "ck_message_author")
    for kind, author, has_id in itertools.product(KINDS, AUTHORS, (False, True)):
        row = (
            "SELECT CAST(:kind AS text) AS kind, CAST(:author AS text) AS author_type,"
            f" {'gen_random_uuid()' if has_id else 'NULL::uuid'} AS author_id"
        )
        values = {"kind": kind, "author": author}
        before = await _holds(
            session, f"({mine.BEFORE_KIND}) AND ({mine.BEFORE_AUTHOR})", row, **values
        )
        after = await _holds(session, f"({kind_now}) AND ({author_now})", row, **values)
        if before:
            assert after, (kind, author, has_id)
        if kind == "mail":  # a mail message: by the system, with no author
            assert after == (author == "system" and not has_id), (author, has_id)
    reporter_now = await _check(session, "ck_work_item_reporter_type")
    for reporter in ("user", "agent", "system"):
        row = "SELECT CAST(:r AS text) AS reporter_type"
        assert await _holds(session, reporter_now, row, r=reporter)
    assert not await _holds(session, mine.BEFORE_REPORTER, row, r="system")


def test_the_migration_contracts_only_the_checks_it_widens() -> None:
    released = V1_0_0  # the release these migrations were written after
    assert check(VERSIONS, released, until=V1_1_0) == []
    revisions = {r.path.name: r for r in load(VERSIONS).values()}
    (mine,) = [r for name, r in revisions.items() if name.endswith("_m11_mail_in_tickets.py")]
    assert mine.contract_of == released
    assert mine.down == ("d7a3f9c1b5e2",)
    assert "only widens" in Path(mine.path).read_text()


def test_the_search_index_is_built_concurrently_after_the_checks_are_validated() -> None:
    """Review R15a-1: `ix_message_search_text` is built `CONCURRENTLY` outside the
    migration's transaction (messaging goes on meanwhile), and the checks the mail in
    tickets adds `NOT VALID` are validated there, not while `message` is held."""
    out = io.StringIO()
    with redirect_stdout(out):
        command.upgrade(alembic_config(), "b6f2d8a4c1e7:c2e8a4f6b9d3", sql=True)
    sql = out.getvalue()
    assert "COMMIT" in sql
    built = sql.index("CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_message_search_text")
    assert sql.index("VALIDATE CONSTRAINT ck_message_kind") < built
    assert sql.index("COMMIT") < sql.index("VALIDATE CONSTRAINT ck_message_kind")
    mine = (VERSIONS / "20270327_f1c5a9e3d7b4_m11_mail_in_tickets.py").read_text()
    assert 'ix_message_search_text",' not in mine and "NOT VALID" in mine
