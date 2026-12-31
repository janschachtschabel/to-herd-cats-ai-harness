"""The SQL of the demo's load (plan Schlusspaket Task 3): its `demo_load` row, the demo
people by their three addresses, what makes an installation not fresh (`standing.py`:
content, people besides the first owner, agents)
and whether a restore came after a load began. Every statement is the organisation's
but `demo_archives` (backups are the installation's)."""

import uuid
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.demo.models import DemoLoad, DemoState
from app.modules.agents.models import Agent
from app.modules.audit.models import AuditLog
from app.modules.boards.models import Board
from app.modules.messaging.models import Message
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.service import GENERAL_SPACE_NAME
from app.modules.tickets.models import WorkItem
from app.modules.users.models import User
from app.modules.wiki.models import Page

RESTORED = "backup.restored"  # the replace's own entry, written into the restored state


async def demo_archives(session: AsyncSession) -> set[str]:
    """The archives made before a demo's load, of every organisation of the
    installation: backup retention spares them, as the administration offers each as
    the way back (`ops/cli_run.run_backup`, review G3-1). The one statement of this
    module across organisations: backups are the installation's."""
    query = select(DemoLoad.archive).where(DemoLoad.archive.is_not(None))
    return {name for name in await session.scalars(query) if name}


class DemoRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, org_id: uuid.UUID, *, lock: bool = False) -> DemoLoad | None:
        query = select(DemoLoad).where(DemoLoad.org_id == org_id)
        if lock:
            query = query.with_for_update()
        return await self.session.scalar(query.execution_options(populate_existing=True))

    async def add(self, values: dict[str, Any]) -> uuid.UUID | None:
        """A new row, or None when the organisation has one already (the unique index
        decides a race between two requests and two API processes)."""
        statement = (
            insert(DemoLoad)
            .values(**values)
            .on_conflict_do_nothing(constraint="uq_demo_load_org")
            .returning(DemoLoad.id)
        )
        return await self.session.scalar(statement)

    async def reset(self, org_id: uuid.UUID, load_id: uuid.UUID, **values: Any) -> None:
        """A new load over the organisation's row (the request holds it locked)."""
        statement = update(DemoLoad).where(DemoLoad.id == load_id, DemoLoad.org_id == org_id)
        await self.session.execute(statement.values(**values))

    async def change(
        self, org_id: uuid.UUID, load_id: uuid.UUID, started_at: datetime, /, **values: Any
    ) -> bool:
        """The runner's write, fenced (review RW2-3): only while the row is still this
        load's, `running` since `started_at`; False when another load took it over."""
        statement = (
            update(DemoLoad)
            .where(
                DemoLoad.id == load_id,
                DemoLoad.org_id == org_id,
                DemoLoad.state == DemoState.RUNNING,
                DemoLoad.started_at == started_at,
            )
            .values(**values)
            .returning(DemoLoad.id)
        )
        return await self.session.scalar(statement) is not None

    async def person(self, org_id: uuid.UUID, user_id: uuid.UUID) -> User | None:
        """One person of the organisation (the load's owner or requester, review RM-10)."""
        query = select(User).where(User.org_id == org_id, User.id == user_id)
        return await self.session.scalar(query)

    async def people(self, org_id: uuid.UUID, emails: Iterable[str]) -> list[User]:
        query = (
            select(User)
            .where(User.org_id == org_id, User.email.in_(list(emails)))
            .order_by(User.email)
        )
        return list((await self.session.scalars(query)).all())

    async def restored_since(self, org_id: uuid.UUID, at: datetime) -> bool:
        query = select(AuditLog.id).where(
            AuditLog.org_id == org_id, AuditLog.action == RESTORED, AuditLog.created_at > at
        )
        return await self.session.scalar(query.limit(1)) is not None

    async def tickets(self, org_id: uuid.UUID) -> int:
        return await self._count(select(func.count()).where(WorkItem.org_id == org_id))

    async def messages(self, org_id: uuid.UUID) -> int:
        """Messages people wrote (system entries and agents' do not count)."""
        query = select(func.count()).where(Message.org_id == org_id, Message.author_type == "user")
        return await self._count(query)

    async def spaces(self, org_id: uuid.UUID) -> int:
        """Team and open spaces but the shipped „Allgemein“."""
        shipped = (Space.kind == SpaceKind.OPEN) & (Space.name == GENERAL_SPACE_NAME)
        query = select(func.count()).where(
            Space.org_id == org_id, Space.kind != SpaceKind.PERSONAL, ~shipped
        )
        return await self._count(query)

    async def pages(self, org_id: uuid.UUID) -> int:
        """Pages outside personal spaces (trashed ones too)."""
        query = (
            select(func.count())
            .select_from(Page)
            .join(Space, Space.id == Page.space_id)
            .where(Page.org_id == org_id, Space.kind != SpaceKind.PERSONAL)
        )
        return await self._count(query)

    async def boards(self, org_id: uuid.UUID) -> int:
        """Whiteboards outside personal spaces (deleted ones too)."""
        query = (
            select(func.count())
            .select_from(Board)
            .join(Space, Space.id == Board.space_id)
            .where(Board.org_id == org_id, Space.kind != SpaceKind.PERSONAL)
        )
        return await self._count(query)

    async def people_besides_owner(self, org_id: uuid.UUID) -> int:
        """People but the first owner, the one the installation was made with (the
        oldest owner by id, a UUIDv7); review RW2-6."""
        first = (
            select(User.id)
            .where(User.org_id == org_id, User.system_role == SystemRole.OWNER)
            .order_by(User.id)
            .limit(1)
            .scalar_subquery()
        )
        query = select(func.count()).where(User.org_id == org_id, User.id.is_distinct_from(first))
        return await self._count(query)

    async def agents(self, org_id: uuid.UUID) -> int:
        """Agents of any kind (review RW2-6), but the chat's built-in one: switching the
        chat on makes no installation used."""
        query = select(func.count()).where(Agent.org_id == org_id, Agent.assistant.is_(False))
        return await self._count(query)

    async def _count(self, query: Any) -> int:
        return int(await self.session.scalar(query) or 0)
