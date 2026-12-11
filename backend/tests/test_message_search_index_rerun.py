"""`c2e8a4f6b9d3` on a database that already holds `ix_message_search_text` (review M11
R16-4): built valid by the earlier `f1c5a9e3d7b4` it stays; left invalid by a failed
build `CONCURRENTLY` it is dropped and built again. Both on the migration's own run
(alembic owns the transaction, as the CLI) and inside a caller's transaction (a
restore, R16-1)."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.db import make_engine
from tests.factories_restore import Target
from tests.test_restore_apply import _scratch, _upgrade_to

BEFORE = "b6f2d8a4c1e7"
REVISION = "c2e8a4f6b9d3"
VALID = (
    "CREATE INDEX ix_message_search_text ON message USING gin (search_tsv)"
    " WHERE kind IN ('human', 'mail') AND deleted_at IS NULL"
)
# Fails on the row below (division by zero), so the build leaves an invalid index.
BROKEN = (
    "CREATE INDEX CONCURRENTLY ix_message_search_text ON organization"
    " ((1 / (length(name) - length(name))))"
)
STATE = (
    "SELECT i.indisvalid, i.indrelid::regclass::text FROM pg_index i"
    " JOIN pg_class c ON c.oid = i.indexrelid WHERE c.relname = 'ix_message_search_text'"
)


async def _leave(conn: AsyncConnection, leftover: str) -> None:
    if leftover == "valid":
        await conn.execute(text(VALID))
        return
    await conn.execute(text("INSERT INTO organization (id, name) VALUES (gen_random_uuid(), 'x')"))
    await conn.commit()
    loose = await conn.execution_options(isolation_level="AUTOCOMMIT")
    with pytest.raises(Exception, match="division by zero"):
        await loose.execute(text(BROKEN))


@pytest.mark.parametrize("leftover", ["valid", "invalid"])
@pytest.mark.parametrize("own_run", [True, False])
async def test_the_index_left_by_an_earlier_run_never_stops_the_migration(
    target: Target, leftover: str, own_run: bool
) -> None:
    async with _scratch(target, "index") as url:
        engine = make_engine(url)
        try:
            async with engine.connect() as conn:
                await conn.begin()
                await conn.run_sync(lambda c: _upgrade_to(c, BEFORE))
                await conn.commit()
                await _leave(conn, leftover)
                await conn.commit()
                if not own_run:
                    await conn.begin()
                await conn.run_sync(lambda c: _upgrade_to(c, REVISION))
                await conn.commit()
                version = await conn.execute(text("SELECT version_num FROM alembic_version"))
                assert version.scalar_one() == REVISION
                assert (await conn.execute(text(STATE))).all() == [(True, "message")]
        finally:
            await engine.dispose()
