"""The migration of the setup wizard (plan Einrichtungsassistent, decision 3): one row of
`installation_setup`, marked completed exactly when a person exists, so an installation
of 1.0.0, or a 1.1.0 build before the wizard, that has people is closed the moment it is migrated. Run on rows
written before it, inside a transaction rolled back afterwards."""

import io
import uuid
from contextlib import redirect_stdout
from datetime import datetime

from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.migrations import alembic_config

BEFORE = "e7c3a1f5b9d2"
REVISION = "f9d5b3a7c1e4"


def _person(connection: Connection) -> None:
    org, user = uuid.uuid4(), uuid.uuid4()
    connection.execute(text("INSERT INTO organization (id, name) VALUES (:id, 'Alt')"), {"id": org})
    connection.execute(
        text(
            "INSERT INTO app_user (id, org_id, email, name, system_role, is_active, locale,"
            " version) VALUES (:id, :org, 'alt@example.com', 'Alt', 'owner', true, 'de', 1)"
        ),
        {"id": user, "org": org},
    )


def _migrate(connection: Connection, *, people: bool) -> list[tuple[int, bytes, datetime | None]]:
    config = alembic_config()
    config.attributes["connection"] = connection
    command.downgrade(config, BEFORE)
    if people:
        _person(connection)
    command.upgrade(config, REVISION)
    rows = connection.execute(text("SELECT id, nonce, completed_at FROM installation_setup")).all()
    command.upgrade(config, "head")
    return [tuple(row) for row in rows]  # type: ignore[misc]


async def _run(engine: AsyncEngine, *, people: bool) -> list[tuple[int, bytes, datetime | None]]:
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            return await connection.run_sync(lambda c: _migrate(c, people=people))
        finally:
            await transaction.rollback()


async def test_a_database_with_people_is_closed_by_the_migration(engine: AsyncEngine) -> None:
    ((one, nonce, completed),) = await _run(engine, people=True)
    assert one == 1 and len(nonce) == 16
    assert completed is not None


async def test_an_empty_database_stays_open(engine: AsyncEngine) -> None:
    ((one, nonce, completed),) = await _run(engine, people=False)
    assert one == 1 and len(nonce) == 16
    assert completed is None


async def test_every_migration_draws_another_nonce(engine: AsyncEngine) -> None:
    ((_, first, _),) = await _run(engine, people=False)
    ((_, second, _),) = await _run(engine, people=False)
    assert first != second


def _tables(connection: Connection) -> set[str]:
    config = alembic_config()
    config.attributes["connection"] = connection
    command.downgrade(config, BEFORE)
    tables = set(inspect(connection).get_table_names())
    command.upgrade(config, "head")
    return tables


async def test_downgrade_drops_the_table(engine: AsyncEngine) -> None:
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            tables = await connection.run_sync(_tables)
        finally:
            await transaction.rollback()
    assert "installation_setup" not in tables and "demo_load" in tables


def test_the_migration_only_expands_and_names_no_contract() -> None:
    out = io.StringIO()
    with redirect_stdout(out):
        command.upgrade(alembic_config(), f"{BEFORE}:{REVISION}", sql=True)
    sql = out.getvalue()
    assert "CREATE TABLE installation_setup" in sql
    assert "DROP" not in sql and "ALTER TABLE" not in sql.replace(
        "ALTER TABLE installation_setup", ""
    )
