"""Drive links (plan M11 decision 7, task 4): `drive_link` attaches one Google Drive file
or folder to exactly one target, a page (`page_id`), a ticket (`ticket_id`) or a space
itself (`space_target`); `space_id` is always the target's space.

- `file_id`: the checked id (`drive/ids.py`); the link to Google is built from it alone
  (`ids.web_link`), never stored from an answer.
- `title` (≤ 255 characters), `mime`, `is_folder`: what Google said when it was
  attached; the title changes only by "Titel aktualisieren" (`links.refresh_title`).
  The only thing anyone without access to the file is shown.
- `account_id`: the connection it was attached through (`ON DELETE SET NULL`: a link
  outlives its connection as its title); `via_space`: that connection was the space's,
  so a new space connection adopts the link once orphaned (`links.adopt_orphans`) and
  the space's connection serves it (`details`).
- `no_ai`: locked for AI (`drive.moderate`, or set when attaching); a lock on any link
  of the same file in the organisation locks every link of it for agents
  (`sight.for_agents_sql`; index `ix_drive_link_locked`).
- `folder_ids`, `walked_at`, `walk_truncated`: what the last walk of a folder found
  (task 5, `walk.folders_under`: on attaching and on "Ordner neu einlesen"); the
  search reads them and never walks.
- `added_by_type`/`added_by_id`: who attached it (a person or an agent).
- `version`: raised by every change (409 `drive.link_version_conflict`).

One link per target and file (three partial unique indexes); at most `MAX_PER_TARGET`
on a page or ticket and `MAX_ON_SPACE` on the space itself, counted under the target's
lock (`links.LinkStore`)."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models_base import Base, OrgScoped, UuidPk

MAX_PER_TARGET = 50
MAX_ON_SPACE = 200
TITLE_MAX = 255
MIME_MAX = 255
FILE_ID_MAX = 128


class TargetKind(StrEnum):
    PAGE = "page"
    TICKET = "ticket"
    SPACE = "space"


@dataclass(frozen=True, slots=True)
class Target:
    """A target as a route names it: a page's or space's id, a ticket's number."""

    kind: TargetKind
    ref: uuid.UUID | int


class DriveLink(UuidPk, OrgScoped, Base):
    __tablename__ = "drive_link"
    __table_args__ = (
        CheckConstraint(
            "(page_id IS NOT NULL)::int + (ticket_id IS NOT NULL)::int + space_target::int = 1",
            name="target",
        ),
        CheckConstraint("file_id ~ '^[A-Za-z0-9_-]{1,128}$'", name="file_id"),
        CheckConstraint("char_length(title) BETWEEN 1 AND 255", name="title"),
        CheckConstraint("added_by_type IN ('user', 'agent')", name="added_by_type"),
        CheckConstraint(
            "(folder_ids IS NULL AND walked_at IS NULL) OR (is_folder AND walked_at IS NOT NULL"
            " AND CASE WHEN jsonb_typeof(folder_ids) = 'array'"
            " THEN jsonb_array_length(folder_ids) BETWEEN 1 AND 200 ELSE false END)",
            name="walk",
        ),
        Index(
            "uq_drive_link_page_file",
            "page_id",
            "file_id",
            unique=True,
            postgresql_where=text("page_id IS NOT NULL"),
        ),
        Index(
            "uq_drive_link_ticket_file",
            "ticket_id",
            "file_id",
            unique=True,
            postgresql_where=text("ticket_id IS NOT NULL"),
        ),
        Index(
            "uq_drive_link_space_file",
            "space_id",
            "file_id",
            unique=True,
            postgresql_where=text("space_target"),
        ),
        Index("ix_drive_link_file", "org_id", "file_id"),
        Index("ix_drive_link_locked", "org_id", "file_id", postgresql_where=text("no_ai")),
        Index("ix_drive_link_account_id", "account_id"),
        Index("ix_drive_link_space_id", "space_id"),
    )

    space_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    page_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("page.id", ondelete="CASCADE")
    )
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("work_item.id", ondelete="CASCADE")
    )
    space_target: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("drive_account.id", ondelete="SET NULL")
    )
    via_space: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    file_id: Mapped[str] = mapped_column(String(FILE_ID_MAX), nullable=False)
    title: Mapped[str] = mapped_column(String(TITLE_MAX), nullable=False)
    mime: Mapped[str] = mapped_column(String(MIME_MAX), nullable=False)
    is_folder: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    no_ai: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    # The last walk of a folder (task 5): the folder and those below it, first the
    # folder itself; when; whether it stopped at its budget. Read by the search.
    folder_ids: Mapped[list[str] | None] = mapped_column(JSONB)
    walked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    walk_truncated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    added_by_type: Mapped[str] = mapped_column(String(16), nullable=False)
    added_by_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    @property
    def target_kind(self) -> TargetKind:
        if self.page_id is not None:
            return TargetKind.PAGE
        return TargetKind.TICKET if self.ticket_id is not None else TargetKind.SPACE

    @property
    def limit(self) -> int:
        return MAX_ON_SPACE if self.space_target else MAX_PER_TARGET
