"""SQL of mailboxes (`mailbox`, plan M11 task 11): one organisation's rows, read and
locked; the counts per owner under an advisory lock; the lists; the bulk pauses and
resumptions, each locking its rows in id order before it writes them (review M11
R3-4)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import Select, and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import advisory_xact_lock
from app.modules.mail.models import Mailbox, MailboxState, PauseCode
from app.modules.users.models import User

# What a resumed row reads as: still waiting for a consent (a Gmail mailbox without its
# address) or a new password after the server refused one (`last_code`), else active.
_RESUMED = case(
    (
        or_(Mailbox.address.is_(None), Mailbox.last_code == "mail.auth_failed"),
        MailboxState.NEEDS_RECONNECT.value,
    ),
    else_=MailboxState.ACTIVE.value,
)


class MailboxRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    def _rows(self) -> Select[Mailbox]:
        return select(Mailbox).where(Mailbox.org_id == self.org_id)

    async def hold_owner(self, owner_id: uuid.UUID) -> None:
        """The advisory lock under which a person's or a space's mailboxes are counted
        and made (two sessions never both make the fourth)."""
        await advisory_xact_lock(self.session, f"mailboxes:{owner_id}")

    async def count_of(self, *, owner_id: uuid.UUID | None, space_id: uuid.UUID | None) -> int:
        stmt = select(func.count()).where(Mailbox.org_id == self.org_id)
        if owner_id is not None:
            stmt = stmt.where(Mailbox.owner_id == owner_id)
        else:
            stmt = stmt.where(Mailbox.space_id == space_id)
        return int(await self.session.scalar(stmt) or 0)

    async def add(self, mailbox: Mailbox) -> Mailbox:
        self.session.add(mailbox)
        await self.session.flush()
        return mailbox

    async def get(self, mailbox_id: uuid.UUID, *, lock: bool = False) -> Mailbox | None:
        stmt = self._rows().where(Mailbox.id == mailbox_id)
        if lock:
            stmt = stmt.with_for_update()
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def by_connector(self, connector_id: uuid.UUID, *, lock: bool = False) -> Mailbox | None:
        stmt = self._rows().where(Mailbox.connector_id == connector_id)
        if lock:
            stmt = stmt.with_for_update()
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def readable_page(
        self,
        user_id: uuid.UUID,
        spaces: Sequence[Select[uuid.UUID]],
        after: uuid.UUID | None,
        limit: int,
    ) -> list[Mailbox]:
        """Her own and those of the spaces every one of `spaces` (as SQL) names, by id."""
        among = and_(*(Mailbox.space_id.in_(s.scalar_subquery()) for s in spaces))
        stmt = self._rows().where(or_(Mailbox.owner_id == user_id, among))
        return await self._page(stmt, after, limit)

    async def all_page(self, after: uuid.UUID | None, limit: int) -> list[Mailbox]:
        return await self._page(self._rows(), after, limit)

    async def _page(
        self, stmt: Select[Mailbox], after: uuid.UUID | None, limit: int
    ) -> list[Mailbox]:
        if after is not None:
            stmt = stmt.where(Mailbox.id > after)
        return list(await self.session.scalars(stmt.order_by(Mailbox.id).limit(limit)))

    async def held_for_client(self, client_id: uuid.UUID) -> list[Mailbox]:
        """The mailboxes whose connector goes through the OAuth app, locked in id order
        before their connectors (M11's lock order): what a moved app takes away."""
        from app.modules.connectors.models import Connector  # noqa: PLC0415

        stmt = (
            self._rows()
            .join(Connector, Connector.id == Mailbox.connector_id)
            .where(Connector.oauth_client_id == client_id)
            .order_by(Mailbox.id)
            .with_for_update(of=Mailbox)
            .execution_options(populate_existing=True)
        )
        return list(await self.session.scalars(stmt))

    async def _locked_ids(self, *where: object) -> list[uuid.UUID]:
        stmt = (
            select(Mailbox.id)
            .where(Mailbox.org_id == self.org_id, *where)  # type: ignore[arg-type]
            .order_by(Mailbox.id)
            .with_for_update()
        )
        return list(await self.session.scalars(stmt))

    async def pause(self, code: PauseCode, *, owner_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        """Every row not paused (of the person, when named) paused with `code`; a
        person's deactivation also takes over the switch's pause of her rows, so the
        switch alone never resumes them. The switch takes over a pause by failures of
        a space's or an active person's row (review R11-2: off, mail rests; on again,
        such a row is resumed like the rest and the intake judges it anew). The ids
        changed, locked in id order first."""
        if owner_id is None:
            active = select(User.id).where(User.id == Mailbox.owner_id, User.is_active)
            ids = await self._locked_ids(
                or_(
                    Mailbox.state != MailboxState.PAUSED,
                    and_(
                        Mailbox.pause_code == PauseCode.FAILURES,
                        or_(Mailbox.owner_id.is_(None), active.exists()),
                    ),
                )
            )
        else:
            ids = await self._locked_ids(
                Mailbox.owner_id == owner_id,
                or_(
                    Mailbox.state != MailboxState.PAUSED,
                    Mailbox.pause_code == PauseCode.SWITCH_OFF,
                ),
            )
        if ids:
            await self.session.execute(
                update(Mailbox)
                .where(Mailbox.id.in_(ids))
                .values(
                    state=MailboxState.PAUSED.value,
                    pause_code=code.value,
                    version=Mailbox.version + 1,
                )
                .execution_options(synchronize_session=False)
            )
        return ids

    async def resume(
        self, code: PauseCode, *, owner_id: uuid.UUID | None = None, still: PauseCode | None
    ) -> list[uuid.UUID]:
        """Every row paused with `code` (of the person, when named): resumed, or, with
        `still`, paused by that code instead. A row of an inactive person stays as it
        is when the switch resumes. The ids resumed or moved, locked in id order first."""
        where = [Mailbox.state == MailboxState.PAUSED, Mailbox.pause_code == code]
        if owner_id is not None:
            where.append(Mailbox.owner_id == owner_id)
        else:
            active = select(User.id).where(User.id == Mailbox.owner_id, User.is_active)
            where.append(or_(Mailbox.owner_id.is_(None), active.exists()))
        ids = await self._locked_ids(*where)
        if not ids:
            return ids
        stmt = update(Mailbox).where(Mailbox.id.in_(ids))
        if still is not None:
            stmt = stmt.values(pause_code=still.value, version=Mailbox.version + 1)
        else:
            # a pause by failures the switch took over comes back with none (note 2)
            stmt = stmt.values(
                state=_RESUMED, pause_code=None, failures=0, version=Mailbox.version + 1
            )
        await self.session.execute(stmt.execution_options(synchronize_session=False))
        return ids

    async def of_owner(self, owner_id: uuid.UUID) -> list[Mailbox]:
        stmt = self._rows().where(Mailbox.owner_id == owner_id).order_by(Mailbox.id)
        return list(await self.session.scalars(stmt.with_for_update()))

    async def of_spaces(self, space_ids: Sequence[uuid.UUID]) -> list[Mailbox]:
        stmt = (
            self._rows()
            .where(and_(Mailbox.space_id.in_(space_ids)))
            .order_by(Mailbox.id)
            .with_for_update()
        )
        return list(await self.session.scalars(stmt))

    async def delete(self, mailbox: Mailbox) -> None:
        await self.session.delete(mailbox)
        await self.session.flush()
