"""Test databases with the extension `vector` in its schema (plan M5 rest decision 16).

The app's role never creates the extension (`core/vector_extension.py`); in a test
the database must hold it before the migrations run:

- `create_database(connection, name)`: `CREATE DATABASE`, from the template
  `HERD_TEST_DATABASE_TEMPLATE` when set (a database that holds schema and extension
  already, for a role that is no superuser), then `ensure`;
- `ensure(url)`: when the extension is not in `herd_vector` and the role is a
  superuser (CI), schema and extension are made (an extension elsewhere is moved);
  else nothing: the migration then refuses with its message.
"""

import os

import asyncpg
from sqlalchemy.engine import URL

from app.core.listen import asyncpg_dsn
from app.core.vector_extension import SCHEMA, STATEMENTS

TEMPLATE = "HERD_TEST_DATABASE_TEMPLATE"
_WHERE = (
    "SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace"
    " WHERE e.extname = 'vector'"
)


async def create_database(connection: asyncpg.Connection, admin: URL, name: str) -> None:
    """Make database `name` through `connection` (to `admin`, another database of the
    same server), then `ensure` it."""
    template = os.environ.get(TEMPLATE)
    clause = f' TEMPLATE "{template}"' if template else ""
    await connection.execute(f'CREATE DATABASE "{name}"{clause}')
    await ensure(admin.set(database=name))


async def ensure(url: URL) -> None:
    connection = await asyncpg.connect(asyncpg_dsn(url))
    try:
        where = await connection.fetchval(_WHERE)
        if where == SCHEMA:
            return
        superuser = "SELECT rolsuper FROM pg_roles WHERE rolname = current_user"
        if not await connection.fetchval(superuser):
            return
        await connection.execute(STATEMENTS[0])
        if where is not None:
            await connection.execute(f"ALTER EXTENSION vector SET SCHEMA {SCHEMA}")
        for statement in STATEMENTS[1:]:
            await connection.execute(statement)
    finally:
        await connection.close()
