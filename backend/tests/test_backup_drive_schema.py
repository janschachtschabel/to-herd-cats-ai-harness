"""The checks the backup copies widen (plan backup nach Google Drive, task 2): every row
valid before stays valid, and what they newly admit is a backup connection alone."""

import itertools

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tests.test_sync_notification_schema import _check, _holds, _module

PURPOSES = ("mcp", "calendar", "drive", "mail", "backup")


@pytest.mark.parametrize("purpose", PURPOSES)
async def test_a_connector_valid_before_stays_valid(purpose: str, session: AsyncSession) -> None:
    mine = _module("backup_drive")
    names = ("purpose", "purpose_personal", "backup_oauth")
    now = " AND ".join([f"({await _check(session, f'ck_connector_{name}')})" for name in names])
    before = f"({mine.BEFORE_PURPOSE}) AND ({mine.BEFORE_OWNER})"
    admitted = set()
    for scope, kind, served in itertools.product(
        ("shared", "personal", "space"), ("oauth", "header", "password"), (True, False)
    ):
        server = "gen_random_uuid()" if served else "NULL::uuid"
        row = (
            f"SELECT CAST(:reason AS text) AS purpose, '{scope}'::text AS scope,"
            f" '{kind}'::text AS auth_kind, {server} AS mcp_server_id"
        )
        valid = await _holds(session, now, row, reason=purpose)
        if purpose != "backup":
            assert valid == await _holds(session, before, row, reason=purpose)
        elif valid:
            admitted.add((scope, kind, served))
    assert admitted == ({("shared", "oauth", False)} if purpose == "backup" else set())


async def test_the_other_checks_only_gain_the_new_word(session: AsyncSession) -> None:
    mine = _module("backup_drive")
    earlier = _module("m11_mail_in_tickets").REASONS
    assert earlier == mine.BEFORE_REASONS
    for name, word in (
        ("ck_notification_reason", "reason"),
        ("ck_oauth_client_purpose", "purpose"),
    ):
        now = await _check(session, name)
        row = f"SELECT CAST(:reason AS text) AS {word}"
        new = "backup_drive" if word == "reason" else "backup"
        assert await _holds(session, now, row, reason=new)
        assert not await _holds(session, now, row, reason="anything")
