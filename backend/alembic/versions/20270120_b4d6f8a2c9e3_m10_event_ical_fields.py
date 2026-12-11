"""m10 event ical fields (plan M10 task 7b, decision 5): `calendar_event.sequence`
(iCalendar's SEQUENCE: rises with every change of when the row happens, written by the
export) and `calendar_event.organizer_email` (an organiser from outside, as an
imported file names her; shown with the event and written by the export).

Expand only: two columns, one with a server default. The previous release (1.0.0)
never names them.

Revision ID: b4d6f8a2c9e3
Revises: a7c2e4f6b8d1
Create Date: 2027-01-20 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b4d6f8a2c9e3"
down_revision: str | None = "a7c2e4f6b8d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "calendar_event",
        sa.Column("sequence", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("calendar_event", sa.Column("organizer_email", sa.String(320), nullable=True))
    op.create_check_constraint(
        op.f("ck_calendar_event_sequence"), "calendar_event", "sequence >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_calendar_event_sequence"), "calendar_event", type_="check")
    op.drop_column("calendar_event", "organizer_email")
    op.drop_column("calendar_event", "sequence")
