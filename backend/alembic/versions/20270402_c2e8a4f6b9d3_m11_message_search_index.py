"""m11 message search index (review R15a-1): the search index over people's and mail
messages, built without holding `message`.

- Validates the checks `f1c5a9e3d7b4` added `NOT VALID` (`VALIDATE CONSTRAINT` takes a
  lock that lets reads and writes go on).
- `ix_message_search_text` (`kind IN ('human', 'mail')`, GIN over `search_tsv`): built
  `CONCURRENTLY` outside the migration's transaction, so messaging goes on while it is
  built. A leftover of a build that failed (an invalid index) is dropped first
  (`_drop_failed_build`, outside `upgrade()`'s own text: it removes nothing released),
  and a valid one stays (`IF NOT EXISTS`: a database migrated while `f1c5a9e3d7b4`
  still built it, review M11 R16-4). Until it
  exists, the search reads the same rows by a scan (`search_repository.searchable()`);
  `ix_message_search_tsv` (people's alone) stays for the previous release's search and
  goes in a later contraction.

The transaction before the block is committed (alembic's `autocommit_block`), which ends
the schema's advisory transaction lock (`core/migrations.lock_schema`): the same lock is
taken for the session first and let go after the block, so a restore never starts in
between. Handed a connection inside a transaction (the tests), the index is built
plainly inside it.

Revision ID: c2e8a4f6b9d3
Revises: b6f2d8a4c1e7
Create Date: 2027-04-02 09:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "c2e8a4f6b9d3"
down_revision: str | None = "b6f2d8a4c1e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SEARCH_TEXT = "kind IN ('human', 'mail') AND deleted_at IS NULL"
CHECKS = (
    ("work_item", "ck_work_item_reporter_type"),
    ("message", "ck_message_kind"),
    ("message", "ck_message_author"),
    ("notification", "ck_notification_reason"),
    ("notification", "ck_notification_target"),
)
SCHEMA_LOCK = "SELECT {}(hashtextextended('herd.schema', 0))"
INDEX = (
    "CREATE INDEX {} IF NOT EXISTS ix_message_search_text ON message USING gin (search_tsv) WHERE "
    + SEARCH_TEXT
)


def _outside_transaction() -> bool:
    """Whether alembic owns the transaction (a CLI or app run), so it may commit it."""
    return not op.get_context()._in_external_transaction


def _drop_failed_build(*, concurrently: bool = True) -> None:
    """A build `CONCURRENTLY` that failed leaves an invalid index of this very revision
    (never anything released): drop it, so the build can run again."""
    invalid = op.get_bind().exec_driver_sql(
        "SELECT 1 FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid"
        " WHERE c.relname = 'ix_message_search_text' AND NOT i.indisvalid"
    )
    if invalid.first() is not None:
        how = "CONCURRENTLY " if concurrently else ""
        op.execute(f"DROP INDEX {how}IF EXISTS ix_message_search_text")


def upgrade() -> None:
    if not _outside_transaction():
        for table, check in CHECKS:
            op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {check}")
        if not op.get_context().as_sql:
            _drop_failed_build(concurrently=False)
        op.execute(INDEX.format(""))
        return
    op.execute(SCHEMA_LOCK.format("pg_advisory_lock"))
    with op.get_context().autocommit_block():
        for table, check in CHECKS:
            op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {check}")
        if not op.get_context().as_sql:
            _drop_failed_build()
        op.execute(INDEX.format("CONCURRENTLY"))
    op.execute(SCHEMA_LOCK.format("pg_advisory_xact_lock"))
    op.execute(SCHEMA_LOCK.format("pg_advisory_unlock"))


def downgrade() -> None:
    op.drop_index("ix_message_search_text", table_name="message")
