"""m5 index new try (review of the finished M5 rest, MC5-1).

`herd_index_enqueue`: a source whose job failed three times (given up by a generation
being built, tried hourly by the one in use) has its attempts begun anew by any change,
and is due at once: what it says now is another text, and a generation being built
waits for it (due at once is what keeps one building). Everything else as before.

Expand only: the function replaced, its signature the same.

Revision ID: f2b4d6a8c1e3
Revises: e9a1c3b5d7f2
Create Date: 2027-05-05 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f2b4d6a8c1e3"
down_revision: str | None = "e9a1c3b5d7f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENQUEUE = """
CREATE OR REPLACE FUNCTION herd_index_enqueue(org uuid, kind text, ids uuid[], quiet boolean)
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
        attempts = CASE WHEN job.attempts >= 3 THEN 0 ELSE job.attempts END,
        queued_at = CASE WHEN quiet AND job.attempts < 3 THEN job.queued_at ELSE now() END,
        due_at = CASE
            WHEN NOT quiet OR job.attempts >= 3 THEN least(job.due_at, now())
            WHEN job.due_at <= job.queued_at THEN job.due_at
            WHEN job.queued_at + interval '10 minutes' <= now() THEN job.due_at
            ELSE least(job.queued_at + interval '10 minutes', now() + interval '1 minute')
        END
$$
"""
BEFORE = """
CREATE OR REPLACE FUNCTION herd_index_enqueue(org uuid, kind text, ids uuid[], quiet boolean)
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


def upgrade() -> None:
    op.execute(sa.text(ENQUEUE))


def downgrade() -> None:
    op.execute(sa.text(BEFORE))
