"""m5 search chunks (plan M5 rest decisions 15, 16, task 11): the semantic index.

Needs the extension `vector` in schema `herd_vector`, which only a superuser makes
(`python -m app.stack db-owner` in every shipped stack): without it the migration
stops with `migrate.vector_missing` and the statements to run
(`core/vector_extension.py`).

Tables `embedding_index`, `search_chunk` (HNSW over the cosine distance) and
`index_job`. Jobs come from triggers (content changes write no outbox event), only in
an organisation that has an index generation (none before the worker loaded a model):

- `page_index` (`herd_index_page`): a page made, changed (title, text, lock, trash,
  space) or deleted; locked or trashed, its chunks and those of its files go at once,
  in the writing transaction; a change of lock, trash or space queues its files too;
- `work_item_index` (`herd_index_ticket`): a ticket made, changed (title, text,
  space) or deleted;
- `attachment_conversion_index` (`herd_index_conversion`): a conversion that turned
  `done` or was one, changed or deleted (with its attachment);
- `attachment_index` (`herd_index_attachment`): a file's lock, page or space changed;
  locked, its chunks go at once;
- `space_index` (`herd_index_space`): a space's AI policy changed: every source of the
  space queued (its chunks go through the jobs, decision 15).

`page.text_version` and `work_item.text_version` (triggers `page_text_version`,
`work_item_text_version`) rise only when the title or the text changes: what a chunk's
`source_version` holds, so a status, a lock or publishing makes no chunk stale (review
RA11-1). A file's is its conversion's `version`.

`herd_index_open` begins every trigger: whether the organisation has a generation, the
generations in use or being built then held `FOR KEY SHARE` (in their order) until the
writer's end. Starting and switching generations hold them `FOR UPDATE`, so a writer
waits for them and its next statement sees what they left (RA11-3, RA11-4). Without a
generation it takes the advisory lock `herd.index.first:<org>` shared and looks again:
the first generation begins under the same lock, exclusive (`indexer.first`).

`herd_index_enqueue` makes or renews one job per generation and source, in the order of
the ids (RA11-6), `version` + 1, so a worker that read the source before writes nothing.
A changed text (`quiet`) waits until it rested for a minute, at most 10 minutes after
the first change (`queued_at`); everything else is due now (`due_at` = `queued_at`, and
no later change of the text moves it; RA11-10). Past the 10 minutes a change leaves
`due_at`: a job released then rests its minute whatever is typed (RC11-2).

`search_chunk.embedding` is stored `PLAIN`, in the row: out of line the exact search
took 2 to 3 times as long (RC11-6).

Expand only: two columns with a default, new tables, functions and triggers.

Revision ID: d7f9b1c3e5a8
Revises: c4e6a8b0d2f5
Create Date: 2027-05-03 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects import postgresql

from app.core.vector_extension import require

revision: str = "d7f9b1c3e5a8"
down_revision: str | None = "c4e6a8b0d2f5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TEXT_VERSION = """
CREATE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (OLD.title, OLD.{text}) IS DISTINCT FROM (NEW.title, NEW.{text}) THEN
        NEW.text_version := OLD.text_version + 1;
    END IF;
    RETURN NEW;
END $$
"""
OPEN = """
CREATE FUNCTION herd_index_open(org uuid) RETURNS boolean LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM embedding_index WHERE org_id = org AND state <> 'retired'
        ORDER BY generation FOR KEY SHARE;
    IF FOUND THEN
        RETURN true;
    END IF;
    PERFORM pg_advisory_xact_lock_shared(hashtextextended('herd.index.first:' || org, 0));
    PERFORM 1 FROM embedding_index WHERE org_id = org AND state <> 'retired'
        ORDER BY generation FOR KEY SHARE;
    RETURN FOUND;
END $$
"""
ENQUEUE = """
CREATE FUNCTION herd_index_enqueue(org uuid, kind text, ids uuid[], quiet boolean)
RETURNS void LANGUAGE sql AS $$
    INSERT INTO index_job AS job
        (id, org_id, index_id, source_type, source_id, queued_at, due_at)
    SELECT gen_random_uuid(), org, i.id, kind, s.id, now(),
        CASE WHEN quiet THEN now() + interval '1 minute' ELSE now() END
    FROM embedding_index i CROSS JOIN unnest(ids) AS s(id)
    WHERE i.org_id = org AND i.state <> 'retired'
    ORDER BY s.id, i.generation
    ON CONFLICT (index_id, source_type, source_id) DO UPDATE SET
        version = job.version + 1,
        queued_at = CASE WHEN quiet THEN job.queued_at ELSE now() END,
        due_at = CASE
            WHEN NOT quiet THEN least(job.due_at, now())
            WHEN job.due_at <= job.queued_at THEN job.due_at
            WHEN job.queued_at + interval '10 minutes' <= now() THEN job.due_at
            ELSE least(job.queued_at + interval '10 minutes', now() + interval '1 minute')
        END
$$
"""
FORGET = """
CREATE FUNCTION herd_index_forget(org uuid, kind text, ids uuid[], jobs boolean)
RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM search_chunk
    WHERE index_id IN (SELECT id FROM embedding_index WHERE org_id = org)
      AND source_type = kind AND source_id = ANY(ids);
    IF jobs THEN
        DELETE FROM index_job
        WHERE index_id IN (SELECT id FROM embedding_index WHERE org_id = org)
          AND source_type = kind AND source_id = ANY(ids);
    END IF;
END $$
"""
PAGE = """
CREATE FUNCTION herd_index_page() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    org uuid := coalesce(NEW.org_id, OLD.org_id);
    files uuid[];
BEGIN
    IF NOT herd_index_open(org) THEN
        RETURN NULL;
    END IF;
    IF TG_OP = 'DELETE' THEN
        PERFORM herd_index_forget(org, 'page', ARRAY[OLD.id], true);
        RETURN NULL;
    END IF;
    files := ARRAY(SELECT id FROM attachment WHERE page_id = NEW.id);
    IF NEW.no_ai OR NEW.trashed_at IS NOT NULL THEN
        PERFORM herd_index_forget(org, 'page', ARRAY[NEW.id], false);
        PERFORM herd_index_forget(org, 'file', files, false);
    END IF;
    IF TG_OP = 'UPDATE' AND (OLD.no_ai, OLD.trashed_at, OLD.space_id)
            IS DISTINCT FROM (NEW.no_ai, NEW.trashed_at, NEW.space_id) THEN
        PERFORM herd_index_enqueue(org, 'page', ARRAY[NEW.id], false);
        PERFORM herd_index_enqueue(org, 'file', files, false);
    ELSIF TG_OP = 'INSERT' OR OLD.text_version <> NEW.text_version THEN
        PERFORM herd_index_enqueue(org, 'page', ARRAY[NEW.id], true);
    END IF;
    RETURN NULL;
END $$
"""
TICKET = """
CREATE FUNCTION herd_index_ticket() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    org uuid := coalesce(NEW.org_id, OLD.org_id);
BEGIN
    IF NOT herd_index_open(org) THEN
        RETURN NULL;
    END IF;
    IF TG_OP = 'DELETE' THEN
        PERFORM herd_index_forget(org, 'ticket', ARRAY[OLD.id], true);
    ELSIF TG_OP = 'UPDATE' AND OLD.space_id <> NEW.space_id THEN
        PERFORM herd_index_enqueue(org, 'ticket', ARRAY[NEW.id], false);
    ELSIF TG_OP = 'INSERT' OR OLD.text_version <> NEW.text_version THEN
        PERFORM herd_index_enqueue(org, 'ticket', ARRAY[NEW.id], true);
    END IF;
    RETURN NULL;
END $$
"""
CONVERSION = """
CREATE FUNCTION herd_index_conversion() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    org uuid := coalesce(NEW.org_id, OLD.org_id);
BEGIN
    IF (TG_OP = 'INSERT' AND NEW.state <> 'done')
            OR (TG_OP = 'UPDATE' AND ((OLD.state <> 'done' AND NEW.state <> 'done')
                OR (OLD.state, OLD.version) IS NOT DISTINCT FROM (NEW.state, NEW.version))) THEN
        RETURN NULL;
    END IF;
    IF NOT herd_index_open(org) THEN
        RETURN NULL;
    END IF;
    IF TG_OP = 'DELETE' THEN
        PERFORM herd_index_forget(org, 'file', ARRAY[OLD.attachment_id], true);
    ELSE
        PERFORM herd_index_enqueue(org, 'file', ARRAY[NEW.attachment_id], false);
    END IF;
    RETURN NULL;
END $$
"""
ATTACHMENT = """
CREATE FUNCTION herd_index_attachment() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (OLD.no_ai, OLD.page_id, OLD.space_id)
            IS NOT DISTINCT FROM (NEW.no_ai, NEW.page_id, NEW.space_id)
            OR NOT herd_index_open(NEW.org_id) THEN
        RETURN NULL;
    END IF;
    IF NEW.no_ai THEN
        PERFORM herd_index_forget(NEW.org_id, 'file', ARRAY[NEW.id], false);
    END IF;
    PERFORM herd_index_enqueue(NEW.org_id, 'file', ARRAY[NEW.id], false);
    RETURN NULL;
END $$
"""
SPACE = """
CREATE FUNCTION herd_index_space() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (OLD.ai_policy, OLD.allowed_locations) IS NOT DISTINCT FROM
            (NEW.ai_policy, NEW.allowed_locations)
            OR NOT herd_index_open(NEW.org_id) THEN
        RETURN NULL;
    END IF;
    PERFORM herd_index_enqueue(NEW.org_id, 'page',
        ARRAY(SELECT id FROM page WHERE space_id = NEW.id), false);
    PERFORM herd_index_enqueue(NEW.org_id, 'ticket',
        ARRAY(SELECT id FROM work_item WHERE space_id = NEW.id), false);
    PERFORM herd_index_enqueue(NEW.org_id, 'file',
        ARRAY(SELECT attachment_id FROM attachment_conversion c
              JOIN attachment a ON a.id = c.attachment_id
              WHERE a.space_id = NEW.id AND c.state = 'done'), false);
    RETURN NULL;
END $$
"""
# (name, table, its text column, function)
TEXT_VERSIONS = (
    ("page_text_version", "page", "content_md", "herd_page_text_version"),
    ("work_item_text_version", "work_item", "description_md", "herd_work_item_text_version"),
)
TRIGGERS = (
    ("page_index", "page", "INSERT OR DELETE OR UPDATE OF title, content_md, no_ai, "
     "trashed_at, space_id", "herd_index_page"),
    ("work_item_index", "work_item", "INSERT OR DELETE OR UPDATE OF title, description_md, "
     "space_id", "herd_index_ticket"),
    ("attachment_conversion_index", "attachment_conversion", "INSERT OR DELETE OR UPDATE",
     "herd_index_conversion"),
    ("attachment_index", "attachment", "UPDATE OF no_ai, page_id, space_id",
     "herd_index_attachment"),
    ("space_index", "space", "UPDATE OF ai_policy, allowed_locations", "herd_index_space"),
)  # fmt: skip
FUNCTIONS = (OPEN, ENQUEUE, FORGET, PAGE, TICKET, CONVERSION, ATTACHMENT, SPACE)


def _uuid(name: str, *args: object, **kw: object) -> sa.Column[object]:
    return sa.Column(name, postgresql.UUID(as_uuid=True), *args, **kw)  # type: ignore[arg-type]


def _org() -> sa.Column[object]:
    return _uuid("org_id", sa.ForeignKey("organization.id", ondelete="CASCADE"), nullable=False)


def _index_id() -> sa.Column[object]:
    return _uuid(
        "index_id", sa.ForeignKey("embedding_index.id", ondelete="CASCADE"), nullable=False
    )


def upgrade() -> None:
    if not context.is_offline_mode():  # a rendered script asks nothing
        require(op.get_bind())
    for trigger, table, column, function in TEXT_VERSIONS:
        op.add_column(
            table, sa.Column("text_version", sa.Integer(), server_default="1", nullable=False)
        )
        op.execute(sa.text(TEXT_VERSION.format(name=function, text=column)))
        op.execute(
            sa.text(
                f"CREATE TRIGGER {trigger} BEFORE UPDATE OF title, {column} ON {table}"
                f" FOR EACH ROW EXECUTE FUNCTION {function}()"
            )
        )
    op.create_table(
        "embedding_index",
        _uuid("id", primary_key=True),
        _org(),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("jobs_total", sa.Integer(), server_default="0", nullable=False),
        sa.Column("jobs_done", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ready_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("state IN ('building', 'ready', 'retired')", name="state"),
        sa.CheckConstraint("jobs_done >= 0 AND jobs_total >= 0", name="counts"),
        sa.UniqueConstraint("org_id", "generation"),
    )
    op.create_index("ix_embedding_index_org_id", "embedding_index", ["org_id"])
    op.create_index(
        "uq_embedding_index_one_per_state",
        "embedding_index",
        ["org_id", "state"],
        unique=True,
        postgresql_where=sa.text("state <> 'retired'"),
    )
    op.create_table(
        "search_chunk",
        _uuid("id", primary_key=True),
        _org(),
        _index_id(),
        sa.Column("source_type", sa.String(16), nullable=False),
        _uuid("source_id", nullable=False),
        sa.Column("source_version", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("text", sa.String(2000), nullable=False),
        sa.Column("embedding", sa.Text(), nullable=False),
        sa.CheckConstraint("source_type IN ('page', 'ticket', 'file')", name="source_type"),
        sa.CheckConstraint("char_length(text) <= 2000", name="text"),
        sa.CheckConstraint("ordinal >= 0", name="ordinal"),
        sa.UniqueConstraint("index_id", "source_type", "source_id", "ordinal"),
    )
    op.execute(
        "ALTER TABLE search_chunk ALTER COLUMN embedding TYPE herd_vector.vector(768)"
        " USING embedding::herd_vector.vector(768)"
    )
    # In the row, not in TOAST (pgvector's default): the exact search reads every vector.
    op.execute("ALTER TABLE search_chunk ALTER COLUMN embedding SET STORAGE PLAIN")
    op.create_index("ix_search_chunk_org_id", "search_chunk", ["org_id"])
    op.execute(
        "CREATE INDEX ix_search_chunk_embedding ON search_chunk"
        " USING hnsw (embedding herd_vector.vector_cosine_ops)"
    )
    op.create_table(
        "index_job",
        _uuid("id", primary_key=True),
        _org(),
        _index_id(),
        sa.Column("source_type", sa.String(16), nullable=False),
        _uuid("source_id", nullable=False),
        sa.Column(
            "queued_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),  # fmt: skip
        sa.Column(
            "due_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),  # fmt: skip
        sa.Column("leased_until", sa.DateTime(timezone=True)),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint("source_type IN ('page', 'ticket', 'file')", name="source_type"),
        sa.CheckConstraint("attempts >= 0", name="attempts"),
        sa.UniqueConstraint("index_id", "source_type", "source_id"),
    )
    op.create_index("ix_index_job_org_id", "index_job", ["org_id"])
    op.create_index("ix_index_job_due", "index_job", ["due_at"])
    for function in FUNCTIONS:
        op.execute(sa.text(function))
    for name, table, events, function in TRIGGERS:
        op.execute(
            sa.text(
                f"CREATE TRIGGER {name} AFTER {events} ON {table}"
                f" FOR EACH ROW EXECUTE FUNCTION {function}()"
            )
        )


def downgrade() -> None:
    for name, table, _events, _function in TRIGGERS:
        op.execute(sa.text(f"DROP TRIGGER {name} ON {table}"))
    for signature in (
        "herd_index_space()", "herd_index_attachment()", "herd_index_conversion()",
        "herd_index_ticket()", "herd_index_page()",
        "herd_index_forget(uuid, text, uuid[], boolean)",
        "herd_index_enqueue(uuid, text, uuid[], boolean)", "herd_index_open(uuid)",
    ):  # fmt: skip
        op.execute(sa.text(f"DROP FUNCTION {signature}"))
    op.drop_table("index_job")
    op.drop_table("search_chunk")
    op.drop_table("embedding_index")
    for trigger, table, _column, function in TEXT_VERSIONS:
        op.execute(sa.text(f"DROP TRIGGER {trigger} ON {table}"))
        op.execute(sa.text(f"DROP FUNCTION {function}()"))
        op.drop_column(table, "text_version")
