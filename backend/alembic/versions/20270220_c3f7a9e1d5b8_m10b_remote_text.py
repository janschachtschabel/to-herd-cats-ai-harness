"""m10b remote text (module review M10b, finding B-2): `calendar_event_link.remote_text`
(nullable text), the iCalendar text of a CalDAV resource as last read for a `two_way`
link, at most 256 KiB and 32 MiB a link in sum (re-check RC-M10b-7; the model defers
it), so a push merges what it models into it and never takes away at the server what
the read left out. Content: deleted with its event link, never logged or answered.

This migration only adds a nullable column; the previous release (1.0.0) knows no
calendar links.

Revision ID: c3f7a9e1d5b8
Revises: b8d4f2a6c1e3
Create Date: 2027-02-20 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3f7a9e1d5b8"
down_revision: str | None = "b8d4f2a6c1e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("calendar_event_link", sa.Column("remote_text", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("calendar_event_link", "remote_text")
