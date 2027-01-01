"""Where a card was laid by hand in its column (spec 2027-01-01-ticket-neben-dem-board).

A table of its own, so ordering a column writes and locks no ticket: no new version, no
change of `updated_at`, nobody editing a card waits. `ticket_id` is no foreign key for the
same reason: checking one would hold every ticket of a column being counted anew, in a
circle with whoever edits one of them (tickets are never deleted one by one).

`since` is the ticket's `status_changed_at` when it was laid there. A place counts only
while the two agree, so it lapses by itself on every way a status changes.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Double
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped


class TicketPlace(OrgScoped, Base):
    __tablename__ = "ticket_place"
    __table_args__ = (CheckConstraint("rank > 0", name="rank"),)

    ticket_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    rank: Mapped[float] = mapped_column(Double, nullable=False)
    since: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
