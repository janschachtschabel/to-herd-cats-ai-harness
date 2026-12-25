"""The copies in Google Drive keep their secrets: the recovery key (this server's and
another's typed to bring its copy back), the app's secret and Google's tokens stand in no
row, log line or answer in clear, and an archive's name in no notification or outbox event;
only `POST …/key` answers with the key."""

import logging

import pytest
from httpx import Response
from sqlalchemy import text

from app.ops import sealing
from tests.factories_backup_drive import (
    DRIVE,
    SECRET,
    Bench,
    _copies_stub,
    _oauth_stub,
    bench,
    copies_google,
    copies_stub,
    oauth_stub,
    public_url,
)
from tests.support.google_upload_stub import Stored

__all__ = [
    "_copies_stub",
    "_oauth_stub",
    "bench",
    "copies_google",
    "copies_stub",
    "oauth_stub",
    "public_url",
]

TABLES = (
    "audit_log",
    "event_outbox",
    "notification",
    "backup_drive",
    "connector",
    "oauth_client",
    "oauth_flow",
)


async def _rows(bench: Bench, *tables: str) -> str:
    async with bench.db.database.session_factory() as session:
        found = [
            str(row)
            for table in tables
            for row in (await session.scalars(text(f"SELECT t::text FROM {table} t"))).all()
        ]
    return "\n".join(found)


async def test_keys_and_tokens_appear_nowhere(
    bench: Bench, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    await bench.connect()
    name = await bench.archive(1)
    await bench.work()
    shown = await bench.owner.post(f"{DRIVE}/key")
    key: str = shown.json()["key"]
    other = sealing.new_key()
    [copy] = bench.google.state.copies()
    marks = {**copy.marks, "key": sealing.key_id(sealing.parse_key(other)).hex()}
    bench.google.state.files["old"] = Stored("old", copy.name, copy.mime, marks, copy.parents)
    answers: list[Response] = [
        await bench.owner.post(f"{DRIVE}/fetch", json={"id": "old", "key": "wrong-" + other}),
        await bench.owner.post(f"{DRIVE}/fetch", json={"id": "old", "key": other}),
    ]
    assert [r.status_code for r in answers] == [422, 202]
    stored = await _rows(bench, *TABLES)  # while the typed key waits for the worker
    await bench.loop.round()
    await bench.archive(2)
    bench.google.state.script["list"] += [(401, "authError")] * 2
    await bench.work()
    answers += [await bench.owner.get(DRIVE), await bench.owner.get("/api/activity")]
    stored += await _rows(bench, *TABLES)
    logged = caplog.text + "\n".join(str(r.__dict__) for r in caplog.records)
    assert "backup.drive_key_shown" in stored and "backup_drive" in logged  # not vacuous

    tokens = bench.oauth.state.issued
    assert tokens
    for secret in (key, other, key.replace("-", ""), SECRET, *map(str, tokens)):
        assert secret not in stored
        assert secret not in logged
        for answer in answers:
            assert secret not in answer.text
    assert name not in await _rows(bench, "notification", "event_outbox")
    assert name not in logged
