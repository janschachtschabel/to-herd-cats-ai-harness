"""The database extension `vector` (pgvector) for the search's chunks (plan M5 rest,
decision 16, task 11).

`vector` is no trusted extension and the app is never a superuser (review M9b F2-1),
so the app never creates it: `python -m app.stack db-owner` does, as the superuser,
before the app in every shipped stack; an operator of a database of her own does it
by hand (`docs/INSTALLATION.md`). It lives in a schema of its own, `SCHEMA`
(`herd_vector`), never in `public`: replacing a running installation drops and makes
schema `public` anew (`ops/swap.py`, `DROP SCHEMA public CASCADE`), which would drop an
extension living there with it, and the app's role could not create it again.

Every use names the schema (`herd_vector.vector(768)`, `OPERATOR(herd_vector.<=>)`),
so nothing depends on a `search_path`; a dump names it too (`ops/dump_toc.py` takes
the schema and the extension, never restores them).

- `missing(conn)`: a code when the extension is not there as needed, else None:
  `MISSING` (`migrate.vector_missing`: no extension `vector`), `ELSEWHERE`
  (`migrate.vector_schema`: in another schema than `herd_vector`).
- `present_on(conn)`: the same for a restore's target (`restore.vector_missing`).
- `MESSAGE`: what the migration says, with the statements to run as a superuser.
"""

from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection

SCHEMA = "herd_vector"
MISSING = "migrate.vector_missing"
ELSEWHERE = "migrate.vector_schema"
RESTORE_MISSING = "restore.vector_missing"
STATEMENTS = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
    f"CREATE EXTENSION IF NOT EXISTS vector SCHEMA {SCHEMA}",
    f"GRANT USAGE ON SCHEMA {SCHEMA} TO PUBLIC",
)
MESSAGE = (
    "the database needs the extension vector (pgvector) in schema "
    f"{SCHEMA}; as a superuser run: " + "; ".join(STATEMENTS) + " (an extension in "
    f"another schema: ALTER EXTENSION vector SET SCHEMA {SCHEMA})"
)
WHERE = text(
    "SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace"
    " WHERE e.extname = 'vector'"
)


def schema_of(conn: Connection) -> str | None:
    """The schema the extension lives in, None without it."""
    found = conn.execute(WHERE).scalar_one_or_none()
    return None if found is None else str(found)


async def present_on(conn: AsyncConnection) -> bool:
    """Whether the extension is in its schema (a restore's check, `restore_checks.py`)."""
    return bool(await conn.scalar(WHERE) == SCHEMA)


def missing(conn: Connection) -> str | None:
    found = schema_of(conn)
    if found is None:
        return MISSING
    return None if found == SCHEMA else ELSEWHERE


class VectorMissing(RuntimeError):
    """The migration's refusal: the code and what to do."""

    def __init__(self, code: str) -> None:
        super().__init__(f"{code}: {MESSAGE}")
        self.code = code


def require(conn: Connection) -> None:
    """Raise `VectorMissing` unless the extension is in its schema."""
    if (code := missing(conn)) is not None:
        raise VectorMissing(code)
