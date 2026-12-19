"""The extension `vector` in its schema (plan M5 rest decision 16, task 11)."""

import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg
import pytest
from sqlalchemy.engine import URL, make_url

from app.core import vector_extension
from app.core.config import get_settings
from app.core.db import make_engine
from app.core.listen import asyncpg_dsn
from app.ops.dump_toc import FUNCTIONS
from app.ops.restore_checks import check_restore
from tests.factories_restore import Target, make_archive, source_settings
from tests.real_db import RealDb


@pytest.fixture
async def bare() -> AsyncIterator[URL]:
    """A database from template0: no extension at all."""
    admin = make_url(get_settings().test_database_url)
    name = f"herd_m5_vec_{uuid.uuid4().hex[:10]}"
    connection = await asyncpg.connect(asyncpg_dsn(admin))
    try:
        await connection.execute(f'CREATE DATABASE "{name}" TEMPLATE template0')
        yield admin.set(database=name)
    finally:
        await connection.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        await connection.close()


async def test_the_test_database_holds_it_in_its_schema() -> None:
    engine = make_engine(get_settings().test_database_url)
    try:
        async with engine.connect() as conn:
            assert await vector_extension.present_on(conn)
            assert await conn.run_sync(vector_extension.missing) is None
    finally:
        await engine.dispose()


async def test_without_it_a_restore_target_and_the_migration_say_so(bare: URL) -> None:
    engine = make_engine(bare.render_as_string(hide_password=False))
    try:
        async with engine.connect() as conn:
            assert not await vector_extension.present_on(conn)
            assert await conn.run_sync(vector_extension.missing) == vector_extension.MISSING
            with pytest.raises(vector_extension.VectorMissing) as refused:
                await conn.run_sync(vector_extension.require)
    finally:
        await engine.dispose()
    assert refused.value.code == "migrate.vector_missing"
    assert "CREATE EXTENSION IF NOT EXISTS vector SCHEMA herd_vector" in str(refused.value)


def test_the_extension_brings_no_function_into_public() -> None:
    assert not any(name.startswith(("vector", "l2_", "cosine_")) for name in FUNCTIONS)


async def test_a_restore_into_a_database_without_it_is_refused(
    real_db: RealDb, target: Target, bare: URL, tmp_path: Path, data_dir: Path
) -> None:
    archive = await make_archive(source_settings(tmp_path, data_dir))
    settings = target.settings.model_copy(
        update={"database_url": bare.render_as_string(hide_password=False)}
    )
    check = await check_restore(settings, archive)
    assert vector_extension.RESTORE_MISSING in check.problems
