"""The setup wizard keeps its secrets (plan Einrichtungsassistent, Task 2 Step 4): after
wrong codes, a refused password, the completion and a second attempt, neither the code
nor the owner's password appears in `audit_log`, `event_outbox`, `rate_limit_hit` or
`installation_setup`, in any log record or in any answer; the request's model never
shows them."""

import logging

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.setup.code import normalised
from app.modules.setup.schemas import SetupIn
from tests.factories_setup import PASSWORD, Fresh, setup_body

CSRF = {"X-Requested-With": "herd"}
TABLES = ("audit_log", "event_outbox", "rate_limit_hit", "installation_setup")
WRONG_PASSWORD = "gravel-meadow-91-x"


async def _rows_as_text(session: AsyncSession) -> str:
    found = [
        str(row)
        for table in TABLES
        for row in (await session.scalars(text(f"SELECT t::text FROM {table} t"))).all()
    ]
    return "\n".join(found)


def _secrets(code: str) -> list[str]:
    bare = code.replace("-", "")
    return [code, bare, bare.lower(), normalised(code), PASSWORD, WRONG_PASSWORD]


def test_the_request_never_shows_the_code_or_the_password() -> None:
    body = SetupIn.model_validate(setup_body("ABCDE-FGHIJ-KLMNO-PQRST"))
    for shown in (repr(body), str(body)):
        assert PASSWORD not in shown
        assert "ABCDE" not in shown


async def test_the_code_and_the_password_appear_nowhere(
    fresh: Fresh,
    client: AsyncClient,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    caplog.set_level(logging.DEBUG)
    near = fresh.code[:-1] + ("A" if fresh.code[-1] != "A" else "B")
    answers: list[Response] = [
        await client.post("/api/setup/code", json={"code": near}, headers=CSRF),
        await client.post("/api/setup", json=setup_body(near), headers=CSRF),
        await client.post("/api/setup/code", json={"code": fresh.code}, headers=CSRF),
        await client.post(
            "/api/setup",
            json=setup_body(fresh.code, password=WRONG_PASSWORD[:5]),
            headers=CSRF,
        ),
        await client.post("/api/setup", json=setup_body(fresh.code), headers=CSRF),
        await client.post(
            "/api/setup", json=setup_body(fresh.code, password=WRONG_PASSWORD), headers=CSRF
        ),
        await client.get("/api/setup/status"),
        await client.get("/api/auth/me"),
    ]
    assert [answer.status_code for answer in answers] == [403, 403, 204, 422, 201, 404, 200, 200]
    captured = capsys.readouterr()
    parts = [answer.text for answer in answers]
    parts += [str(dict(answer.headers)) for answer in answers]
    parts += [await _rows_as_text(fresh.session), captured.out, captured.err]
    parts += [record.getMessage() + str(record.__dict__) for record in caplog.records]
    seen = "\n".join(parts)
    assert "setup.completed" in seen  # the rows were read
    for secret in [*_secrets(fresh.code), *_secrets(near)[:4]]:
        assert secret not in seen, secret
    assert WRONG_PASSWORD[:5] not in seen
