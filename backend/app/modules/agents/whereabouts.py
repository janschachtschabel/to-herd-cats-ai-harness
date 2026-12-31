"""The SQL of where what a run read is now (`told.py`, `ReadRepository.now`): everything
asked about is looked up at once, in at most one statement a kind, and each reading is
then judged from it alone (`Found.of`). Never kept from one check to the next: a lock set
meanwhile counts."""

import uuid
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import not_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.reading_repository import BoardReadingRepository
from app.modules.drive.link_models import DriveLink
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.sight import locked_sql
from app.modules.tickets.models import WorkItem
from app.modules.wiki.file_reading_repository import FileReadingRepository
from app.modules.wiki.models import Page, PageStatus


class ReadIds(Protocol):
    @property
    def pages(self) -> set[uuid.UUID]: ...
    @property
    def tickets(self) -> set[uuid.UUID]: ...
    @property
    def drive_links(self) -> set[uuid.UUID]: ...
    @property
    def drive_files(self) -> set[str]: ...
    @property
    def attachments(self) -> set[uuid.UUID]: ...
    @property
    def boards(self) -> set[uuid.UUID]: ...


@dataclass(slots=True)
class Ids:
    """What several readings read, together."""

    pages: set[uuid.UUID] = field(default_factory=set)
    tickets: set[uuid.UUID] = field(default_factory=set)
    drive_links: set[uuid.UUID] = field(default_factory=set)
    drive_files: set[str] = field(default_factory=set)
    attachments: set[uuid.UUID] = field(default_factory=set)
    boards: set[uuid.UUID] = field(default_factory=set)

    def add(self, reads: ReadIds) -> None:
        self.pages |= reads.pages
        self.tickets |= reads.tickets
        self.drive_links |= reads.drive_links
        self.drive_files |= reads.drive_files
        self.attachments |= reads.attachments
        self.boards |= reads.boards


@dataclass(frozen=True, slots=True)
class Whereabouts:
    spaces: set[uuid.UUID]
    blocked: bool
    drafts: set[uuid.UUID] = field(default_factory=set)  # the spaces of pages that are drafts


@dataclass(slots=True)
class Found:
    """What was asked about, as it is now; `open_*`: there and not locked for AI."""

    spaces: dict[uuid.UUID, uuid.UUID] = field(default_factory=dict)  # of pages and tickets
    open_pages: set[uuid.UUID] = field(default_factory=set)
    drafts: set[uuid.UUID] = field(default_factory=set)  # pages
    open_attachments: set[uuid.UUID] = field(default_factory=set)
    open_boards: set[uuid.UUID] = field(default_factory=set)
    open_links: set[uuid.UUID] = field(default_factory=set)
    locked_files: set[str] = field(default_factory=set)

    def of(self, reads: ReadIds) -> Whereabouts:
        """Where the pages and tickets of a reading are now. A page trashed, deleted or
        locked for AI (`no_ai`) since, or a ticket deleted, makes it `blocked`; so does
        a Drive link it read through that is gone or locked for AI (its own lock or its
        page's) since, or a file of a chain it read locked anywhere (review G2-1), or an
        attachment whose text it read that is gone or locked for AI since (its page is
        among `pages`; plan M5 rest, task 5, U3), or a whiteboard deleted or locked for AI
        since."""
        placed = {one for one in reads.pages | reads.tickets if one in self.spaces}
        still_open = (
            reads.pages <= self.open_pages
            and reads.tickets <= placed
            and reads.attachments <= self.open_attachments
            and reads.boards <= self.open_boards
            and reads.drive_links <= self.open_links
            and reads.drive_files.isdisjoint(self.locked_files)
        )
        return Whereabouts(
            {self.spaces[one] for one in placed},
            not still_open,
            {self.spaces[one] for one in reads.pages & self.drafts},
        )


async def find(session: AsyncSession, org_id: uuid.UUID, reads: ReadIds) -> Found:
    found = Found()
    if reads.pages:
        pages = select(Page.id, Page.space_id, Page.no_ai, Page.trashed_at, Page.status).where(
            Page.org_id == org_id, Page.id.in_(sorted(reads.pages))
        )
        for page_id, space_id, no_ai, trashed_at, status in await session.execute(pages):
            found.spaces[page_id] = space_id
            if not no_ai and trashed_at is None:
                found.open_pages.add(page_id)
            if status == PageStatus.DRAFT:
                found.drafts.add(page_id)
    if reads.tickets:
        tickets = select(WorkItem.id, WorkItem.space_id).where(
            WorkItem.org_id == org_id, WorkItem.id.in_(sorted(reads.tickets))
        )
        found.spaces.update((one, space) for one, space in await session.execute(tickets))
    if reads.attachments:
        files = FileReadingRepository(session, org_id)
        found.open_attachments = await files.still_open(reads.attachments)
    if reads.boards:
        boards = BoardReadingRepository(session, org_id)
        found.open_boards = await boards.still_open(reads.boards)
    if reads.drive_links:
        links = select(DriveLink.id).where(
            DriveLink.org_id == org_id,
            DriveLink.id.in_(sorted(reads.drive_links)),
            not_(locked_sql(DriveLink)),
        )
        found.open_links = set(await session.scalars(links))
    if reads.drive_files:
        drive = LinkRepository(session, org_id)
        found.locked_files = await drive.locked_among(sorted(reads.drive_files))
    return found
