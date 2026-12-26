"""The SQL of Drive links (plan M11 task 4); every statement scoped by the organisation."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Text, and_, exists, func, or_, select, update
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.repository import advisory_xact_lock
from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.drive.link_models import DriveLink, TargetKind
from app.modules.drive.sight import (
    for_agents_sql,
    locked_elsewhere_sql,
    locked_sql,
    readable_links_sql,
    way_in_sql,
)
from app.modules.spaces.models import Space
from app.modules.tickets.models import WorkItem
from app.modules.wiki.models import Page


def target_sql(kind: TargetKind, target_id: uuid.UUID) -> ColumnElement[bool]:
    """The links of one target (a page's, a ticket's or a space's own id)."""
    if kind == TargetKind.PAGE:
        return DriveLink.page_id == target_id
    if kind == TargetKind.TICKET:
        return DriveLink.ticket_id == target_id
    return and_(DriveLink.space_target, DriveLink.space_id == target_id)


class LinkRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, link: DriveLink) -> DriveLink:
        self.session.add(link)
        await self.session.flush()
        return link

    async def get(self, link_id: uuid.UUID, *, lock: bool = False) -> DriveLink | None:
        stmt = select(DriveLink).where(DriveLink.org_id == self.org_id, DriveLink.id == link_id)
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        found: DriveLink | None = await self.session.scalar(stmt)
        return found

    async def of_file(
        self, kind: TargetKind, target_id: uuid.UUID, file_id: str, *, lock: bool = True
    ) -> DriveLink | None:
        """The target's link to the file, locked (the target is held already); without
        `lock` only read (a look before Google is asked further, task 5's walk)."""
        stmt = (
            select(DriveLink)
            .where(
                DriveLink.org_id == self.org_id,
                target_sql(kind, target_id),
                DriveLink.file_id == file_id,
            )
            .execution_options(populate_existing=True)
        )
        if lock:
            stmt = stmt.with_for_update()
        found: DriveLink | None = await self.session.scalar(stmt)
        return found

    async def count(self, kind: TargetKind, target_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            DriveLink.org_id == self.org_id, target_sql(kind, target_id)
        )
        return int(await self.session.scalar(stmt) or 0)

    async def page(
        self, kind: TargetKind, target_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> list[tuple[DriveLink, bool]]:
        """The target's links in the order they were made, each with whether the same
        file is locked for AI elsewhere."""
        stmt = (
            select(DriveLink, locked_elsewhere_sql())
            .where(DriveLink.org_id == self.org_id, target_sql(kind, target_id))
            .order_by(DriveLink.id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(DriveLink.id > after)
        return [(row[0], bool(row[1])) for row in await self.session.execute(stmt)]

    async def locked_elsewhere(self, link_id: uuid.UUID) -> bool:
        stmt = select(locked_elsewhere_sql()).where(
            DriveLink.org_id == self.org_id, DriveLink.id == link_id
        )
        return bool(await self.session.scalar(stmt))

    async def any_locked(self, file_ids: Sequence[str]) -> bool:
        """Whether a link of any of the files or folders is locked for AI anywhere in
        the organisation (its own lock or its page's), or a locked folder link's last
        walk holds one of them (`drive/locks.py`, review M11 R6-1)."""
        found = select(DriveLink.id).where(self._reaching(file_ids), locked_sql(DriveLink))
        stmt = select(exists(found))
        return bool(await self.session.scalar(stmt))

    async def locked_among(self, file_ids: Sequence[str]) -> set[str]:
        """Those of the files and folders for which `any_locked` holds."""
        stmt = select(DriveLink.file_id, DriveLink.is_folder, DriveLink.folder_ids).where(
            self._reaching(file_ids), locked_sql(DriveLink)
        )
        locked: set[str] = set()
        for file_id, is_folder, walked in await self.session.execute(stmt):
            locked |= {file_id, *((walked or ()) if is_folder else ())}
        return locked & set(file_ids)

    async def closed_to_ai(self, space_id: uuid.UUID) -> bool:
        """Whether the space's policy lets no AI read it (`none`), as committed now."""
        stmt = select(Space.ai_policy == AiPolicy.NONE.value).where(
            Space.org_id == self.org_id, Space.id == space_id
        )
        return bool(await self.session.scalar(stmt))

    def _reaching(self, file_ids: Sequence[str]) -> ColumnElement[bool]:
        """The links whose lock counts for the files: to one of them, or to a folder
        whose last walk holds one."""
        named = list(file_ids)
        walked = and_(
            DriveLink.is_folder,
            DriveLink.folder_ids.has_any(postgresql.array(named, type_=Text)),
        )
        return and_(DriveLink.org_id == self.org_id, or_(DriveLink.file_id.in_(named), walked))

    async def hold_pages_reaching(self, file_ids: Sequence[str]) -> None:
        """The pages those links hang on, `FOR SHARE` in id order: a page's lock for AI
        being set is waited for, one set later waits."""
        pages = select(DriveLink.page_id).where(
            self._reaching(file_ids), DriveLink.page_id.is_not(None)
        )
        stmt = (
            select(Page.id)
            .where(Page.org_id == self.org_id, Page.id.in_(pages))
            .order_by(Page.id)
            .with_for_update(read=True)
        )
        await self.session.execute(stmt)

    async def hold_reaching(self, file_ids: Sequence[str]) -> None:
        """Those links `FOR SHARE` in id order, as their pages above; then the files
        themselves (`hold_file`), so no link locked from the start is being made."""
        stmt = (
            select(DriveLink.id)
            .where(self._reaching(file_ids))
            .order_by(DriveLink.id)
            .with_for_update(read=True)
        )
        await self.session.execute(stmt)
        for file_id in sorted(file_ids):
            await self.hold_file(file_id)

    async def hold_file(self, file_id: str) -> None:
        """Until the transaction ends, one writer that locks the file for AI by a new
        link or copies it (`locks.py`); taken after any row of a link."""
        await advisory_xact_lock(self.session, f"drive-file:{self.org_id}:{file_id}")

    async def readable_folders(self, actor: Actor, limit: int) -> list[DriveLink]:
        """The folder links she reads (task 5's search), oldest first."""
        stmt = (
            select(DriveLink)
            .where(readable_links_sql(actor), DriveLink.is_folder)
            .order_by(DriveLink.id)
            .limit(limit)
        )
        return list(await self.session.scalars(stmt))

    async def agents_see(
        self,
        actor: Actor,
        location: DataLocation,
        *where: ColumnElement[bool],
        limit: int,
    ) -> list[DriveLink]:
        """The links a run's actor reads that agents may know of at all (`sight`:
        `readable_links_sql` of the run's actor, its read scope included, and
        `for_agents_sql`: policy and every lock, I8), in the order they were made."""
        stmt = (
            select(DriveLink)
            .where(
                readable_links_sql(actor),
                for_agents_sql(actor.org_id, location),
                *where,
            )
            .order_by(DriveLink.id)
            .limit(limit)
        )
        return list(await self.session.scalars(stmt))

    async def readable(
        self, actor: Actor, link_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[DriveLink, bool]]:
        """Those of the links she still reads, each with `locked_elsewhere`."""
        if not link_ids:
            return {}
        stmt = select(DriveLink, locked_elsewhere_sql()).where(
            readable_links_sql(actor), DriveLink.id.in_(link_ids)
        )
        return {row[0].id: (row[0], bool(row[1])) for row in await self.session.execute(stmt)}

    async def folders_via(self, space_id: uuid.UUID, account_id: uuid.UUID) -> set[str]:
        """The folders linked in the space through the space's connection, on a target
        that is still a way in (`way_in_sql`: no trashed page, no draft; MA-1)."""
        stmt = select(DriveLink.file_id).where(
            DriveLink.org_id == self.org_id,
            DriveLink.space_id == space_id,
            DriveLink.account_id == account_id,
            DriveLink.via_space,
            DriveLink.is_folder,
            way_in_sql(),
        )
        return set(await self.session.scalars(stmt))

    async def adopt(self, space_id: uuid.UUID, account_id: uuid.UUID) -> Sequence[uuid.UUID]:
        """The space's orphaned links made through a space connection, bound to
        `account_id`; their ids."""
        stmt = (
            update(DriveLink)
            .where(
                DriveLink.org_id == self.org_id,
                DriveLink.space_id == space_id,
                DriveLink.account_id.is_(None),
                DriveLink.via_space,
            )
            .values(account_id=account_id, version=DriveLink.version + 1)
            .returning(DriveLink.id)
            .execution_options(synchronize_session=False)
        )
        return list(await self.session.scalars(stmt))

    async def ticket_number(self, ticket_id: uuid.UUID) -> int | None:
        """The number a ticket's routes name it by."""
        stmt = select(WorkItem.number).where(
            WorkItem.org_id == self.org_id, WorkItem.id == ticket_id
        )
        found: int | None = await self.session.scalar(stmt)
        return found

    async def delete(self, link: DriveLink) -> None:
        await self.session.delete(link)
        await self.session.flush()
