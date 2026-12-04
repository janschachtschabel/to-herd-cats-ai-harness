"""Remote objects of mirror copies still to be deleted at the provider (plan M10 task
16, review R16-1).

A copy is deleted remotely through its event link; whatever takes that event link
away first (the event deleted outright, its calendar archived or emptied, the copy no
longer due, the copy target let go or unlinked) keeps the copy's remote object here,
in the same transaction and set-based: the account, the remote calendar's id
(`calendar_remote_id`, the link's `remote_id`: the account's round deletes it even once
the link is gone) and the object's `remote_id` and last `etag`. A round of the account
works them off (`remote_deletions.work_off`: `If-Match` where an ETag is known, a
404/410 is done) and deletes each row once its deletion is sent. Rows go with their
account; one no round reached in 30 days goes by the upkeep (`core/retention.py`). The
`id` is made by the database: the rows are written by one INSERT … SELECT."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped
from app.modules.calendars.sync.models import ETAG_MAX, REMOTE_ID_MAX


class CalendarRemoteDeletion(OrgScoped, Base):
    __tablename__ = "calendar_remote_deletion"
    __table_args__ = (
        Index("ix_calendar_remote_deletion_account_id", "account_id"),
        Index("ix_calendar_remote_deletion_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("calendar_account.id", ondelete="CASCADE"),
        nullable=False,
    )
    calendar_remote_id: Mapped[str] = mapped_column(String(REMOTE_ID_MAX), nullable=False)
    remote_id: Mapped[str] = mapped_column(String(REMOTE_ID_MAX), nullable=False)
    etag: Mapped[str | None] = mapped_column(String(ETAG_MAX))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
