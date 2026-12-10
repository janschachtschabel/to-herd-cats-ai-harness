"""SQL of Drive connections (`drive_account`, plan M11 task 3): one organisation's rows,
read and locked; the counts per owner under an advisory lock; the bulk pauses and
resumptions; the people told when one needs a new consent."""

import uuid
from collections.abc import Sequence

from sqlalchemy import Select, and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import advisory_xact_lock
from app.modules.drive.models import AccountState, DriveAccount, PauseCode
from app.modules.users.models import User

# What a resumed row reads as: still waiting for a consent or a new one after Google
# refused it (`last_code`), else active again.
_RESUMED = case(
    (
        or_(DriveAccount.google_sub_hash.is_(None), DriveAccount.last_code.is_not(None)),
        AccountState.NEEDS_RECONNECT.value,
    ),
    else_=AccountState.ACTIVE.value,
)


class DriveAccountRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    def _rows(self) -> Select[DriveAccount]:
        return select(DriveAccount).where(DriveAccount.org_id == self.org_id)

    async def hold_owner(self, owner_id: uuid.UUID) -> None:
        """The advisory lock under which a person's or a space's connections are
        counted and made (two sessions never both make the fourth)."""
        await advisory_xact_lock(self.session, f"drive-accounts:{owner_id}")

    async def count_personal(self, user_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            DriveAccount.org_id == self.org_id, DriveAccount.owner_id == user_id
        )
        return int(await self.session.scalar(stmt) or 0)

    async def count_space(self, space_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            DriveAccount.org_id == self.org_id, DriveAccount.space_id == space_id
        )
        return int(await self.session.scalar(stmt) or 0)

    async def add(self, account: DriveAccount) -> DriveAccount:
        self.session.add(account)
        await self.session.flush()
        return account

    async def get(self, account_id: uuid.UUID, *, lock: bool = False) -> DriveAccount | None:
        stmt = self._rows().where(DriveAccount.id == account_id)
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def of_space(self, space_id: uuid.UUID) -> DriveAccount | None:
        return await self.session.scalar(self._rows().where(DriveAccount.space_id == space_id))

    async def by_connector(
        self, connector_id: uuid.UUID, *, lock: bool = False
    ) -> DriveAccount | None:
        stmt = self._rows().where(DriveAccount.connector_id == connector_id)
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def mine_page(
        self,
        user_id: uuid.UUID,
        member_spaces: Select[uuid.UUID],
        after: uuid.UUID | None,
        limit: int,
    ) -> list[DriveAccount]:
        """Her own and those of the spaces she belongs to (never by admin power)."""
        stmt = self._rows().where(
            or_(
                DriveAccount.owner_id == user_id,
                DriveAccount.space_id.in_(member_spaces.scalar_subquery()),
            )
        )
        return await self._page(stmt, after, limit)

    async def all_page(self, after: uuid.UUID | None, limit: int) -> list[DriveAccount]:
        return await self._page(self._rows(), after, limit)

    async def _page(
        self, stmt: Select[DriveAccount], after: uuid.UUID | None, limit: int
    ) -> list[DriveAccount]:
        if after is not None:
            stmt = stmt.where(DriveAccount.id > after)
        return list(await self.session.scalars(stmt.order_by(DriveAccount.id).limit(limit)))

    async def personal_active(self, user_id: uuid.UUID) -> list[DriveAccount]:
        stmt = self._rows().where(
            DriveAccount.owner_id == user_id,
            DriveAccount.state == AccountState.ACTIVE,
            DriveAccount.connector_id.is_not(None),
        )
        return list(await self.session.scalars(stmt.order_by(DriveAccount.id)))

    async def held_for_client(self, client_id: uuid.UUID) -> list[DriveAccount]:
        """The connections whose connector goes through the OAuth app, locked in id
        order before their connectors (M11's lock order): what a moved app takes away."""
        from app.modules.connectors.models import Connector  # noqa: PLC0415

        stmt = (
            self._rows()
            .join(Connector, Connector.id == DriveAccount.connector_id)
            .where(Connector.oauth_client_id == client_id)
            .order_by(DriveAccount.id)
            .with_for_update(of=DriveAccount)
            .execution_options(populate_existing=True)
        )
        return list(await self.session.scalars(stmt))

    async def pause(self, code: PauseCode, *, owner_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        """Every row not paused (of the person, when named) paused with `code`; a
        person's deactivation also takes over the switch's pause of her rows, so the
        switch alone never resumes them. The ids changed."""
        stmt = update(DriveAccount).where(DriveAccount.org_id == self.org_id)
        if owner_id is None:
            stmt = stmt.where(DriveAccount.state != AccountState.PAUSED)
        else:
            stmt = stmt.where(
                DriveAccount.owner_id == owner_id,
                or_(
                    DriveAccount.state != AccountState.PAUSED,
                    DriveAccount.pause_code == PauseCode.SWITCH_OFF,
                ),
            )
        stmt = stmt.values(
            state=AccountState.PAUSED.value,
            pause_code=code.value,
            version=DriveAccount.version + 1,
        )
        return list(await self.session.scalars(stmt.returning(DriveAccount.id)))

    async def resume(
        self, code: PauseCode, *, owner_id: uuid.UUID | None = None, still: PauseCode | None
    ) -> list[uuid.UUID]:
        """Every row paused with `code` (of the person, when named): resumed, or, with
        `still`, paused by that code instead. A row of an inactive person stays as it
        is when the switch resumes. The ids resumed or moved."""
        stmt = update(DriveAccount).where(
            DriveAccount.org_id == self.org_id,
            DriveAccount.state == AccountState.PAUSED,
            DriveAccount.pause_code == code,
        )
        if owner_id is not None:
            stmt = stmt.where(DriveAccount.owner_id == owner_id)
        else:
            active = select(User.id).where(User.id == DriveAccount.owner_id, User.is_active)
            stmt = stmt.where(or_(DriveAccount.owner_id.is_(None), active.exists()))
        if still is not None:
            stmt = stmt.values(pause_code=still.value, version=DriveAccount.version + 1)
        else:
            stmt = stmt.values(state=_RESUMED, pause_code=None, version=DriveAccount.version + 1)
        return list(await self.session.scalars(stmt.returning(DriveAccount.id)))

    async def of_owner(self, owner_id: uuid.UUID) -> list[DriveAccount]:
        stmt = self._rows().where(DriveAccount.owner_id == owner_id).order_by(DriveAccount.id)
        return list(await self.session.scalars(stmt.with_for_update()))

    async def of_spaces(self, space_ids: Sequence[uuid.UUID]) -> list[DriveAccount]:
        stmt = (
            self._rows()
            .where(and_(DriveAccount.space_id.in_(space_ids)))
            .order_by(DriveAccount.id)
            .with_for_update()
        )
        return list(await self.session.scalars(stmt))

    async def delete(self, account: DriveAccount) -> None:
        await self.session.delete(account)
        await self.session.flush()
