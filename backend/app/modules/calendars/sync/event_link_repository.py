"""The SQL of linked events (plan M10 task 13b): a link's event links, what a round
reads and sends of them, the rows the account's person sees in full, the conflicts a
round keeps and the tombstones it purges; scoped by the account's organisation.
`unsent_deletion` is the tombstone upkeep's exemption (review R13b-11)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import (
    ColumnElement,
    String,
    all_,
    and_,
    delete,
    exists,
    func,
    literal,
    or_,
    select,
)
from sqlalchemy import update as sql_update
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.core.actor import Actor
from app.modules.calendars import sight
from app.modules.calendars.attendee_models import CalendarEventAttendee as Attendee
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical.drafts import Response
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import (
    CalendarEventLink,
    CalendarLink,
    EventLinkState,
    LinkMode,
    LinkStatus,
)
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository


def _texts(values: Sequence[str]) -> ColumnElement[list[str]]:
    """One array parameter (a full read may name 20,000 ids)."""
    return literal(list(values), ARRAY(String))


def unsent_deletion() -> ColumnElement[bool]:
    """A tombstone (the correlated `calendar_event` row) whose deletion is not yet
    sent: it, or its series, has an event link that is not `synced`. The upkeep spares
    it; it goes with its link, or once the deletion is sent (`purge_tombstones`). A
    mirror copy spares nothing (task 16, review R16-9: its event lives elsewhere, and
    an invitee's account that does not sync would hold it): the upkeep keeps its remote
    object to delete first (`remote_deletion_repository.keep_copies_of_tombstones`).
    Only a link that sends spares one (review M10b-A-2): `two_way` and `ok`; any other
    never sends the deletion, so nothing would ever let it go."""
    return exists().where(
        or_(
            CalendarEventLink.event_id == CalendarEvent.id,
            CalendarEventLink.event_id == CalendarEvent.series_id,
        ),
        CalendarEventLink.state != EventLinkState.SYNCED,
        CalendarEventLink.copy.is_(False),
        CalendarLink.id == CalendarEventLink.link_id,
        CalendarLink.mode == LinkMode.TWO_WAY,
        CalendarLink.state == LinkStatus.OK,
    )


class EventLinkRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def _one(
        self, *where: ColumnElement[bool], text: bool = False
    ) -> CalendarEventLink | None:
        stmt = select(CalendarEventLink).where(CalendarEventLink.org_id == self.org_id, *where)
        if text:  # deferred: loaded only where a push merges (re-check RC-M10b-7)
            stmt = stmt.options(undefer(CalendarEventLink.remote_text))
        found: CalendarEventLink | None = await self.session.scalar(
            stmt.with_for_update().execution_options(populate_existing=True)
        )
        return found

    async def text_bytes(self, link_id: uuid.UUID, event_link_id: uuid.UUID | None = None) -> int:
        """The octets of the texts the link keeps (`remote_text`), or of one event
        link's (the stored length, never the text read)."""
        where = (
            CalendarEventLink.link_id == link_id
            if event_link_id is None
            else CalendarEventLink.id == event_link_id
        )
        found = await self.session.scalar(
            select(
                func.coalesce(func.sum(func.octet_length(CalendarEventLink.remote_text)), 0)
            ).where(CalendarEventLink.org_id == self.org_id, where)
        )
        return int(found or 0)

    async def event_link(self, link_id: uuid.UUID, remote_id: str) -> CalendarEventLink | None:
        return await self._one(
            CalendarEventLink.link_id == link_id, CalendarEventLink.remote_id == remote_id
        )

    async def event_link_by_id(
        self, event_link_id: uuid.UUID, *, text: bool = False
    ) -> CalendarEventLink | None:
        return await self._one(CalendarEventLink.id == event_link_id, text=text)

    async def of_event(self, link_id: uuid.UUID, event_id: uuid.UUID) -> CalendarEventLink | None:
        """The link's event link of the event (one at most), locked."""
        return await self._one(
            CalendarEventLink.link_id == link_id, CalendarEventLink.event_id == event_id
        )

    async def known(self, link_id: uuid.UUID, remote_ids: Sequence[str]) -> set[str]:
        """Which of `remote_ids` the link holds already."""
        stmt = select(CalendarEventLink.remote_id).where(
            CalendarEventLink.org_id == self.org_id,
            CalendarEventLink.link_id == link_id,
            CalendarEventLink.remote_id == func.any(_texts(remote_ids)),
        )
        return set((await self.session.scalars(stmt)).all())

    async def count(self, link_id: uuid.UUID) -> int:
        """The link's events (its copies are none, task 16, review R16-10)."""
        stmt = select(func.count()).where(
            CalendarEventLink.org_id == self.org_id,
            CalendarEventLink.link_id == link_id,
            CalendarEventLink.copy.is_(False),
        )
        return int(await self.session.scalar(stmt) or 0)

    async def mark_met(self, link_id: uuid.UUID, remote_ids: Sequence[str], read: int) -> None:
        """The full read `read` met these remote objects."""
        await self.session.execute(
            sql_update(CalendarEventLink)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.remote_id == func.any(_texts(remote_ids)),
            )
            .values(met_in_read=read)
            .execution_options(synchronize_session=False)
        )

    async def unmet(self, link_id: uuid.UUID, read: int, limit: int) -> list[CalendarEventLink]:
        """At most `limit` of the link's reconciled events the full read `read` did not
        meet (gone remotely), locked in id order; ones made here and not yet confirmed
        are left (never sent)."""
        stmt = (
            select(CalendarEventLink)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.content_hash.is_not(None),
                or_(
                    CalendarEventLink.met_in_read.is_(None),
                    CalendarEventLink.met_in_read < read,
                ),
            )
            .order_by(CalendarEventLink.id)
            .limit(limit)
            .with_for_update()
        )
        return list((await self.session.scalars(stmt)).all())

    async def to_push(self, link_id: uuid.UUID, limit: int) -> list[uuid.UUID]:
        """The link's events changed here or not yet confirmed (`pending`, `dirty`)."""
        stmt = (
            select(CalendarEventLink.id)
            .where(
                CalendarEventLink.org_id == self.org_id,
                CalendarEventLink.link_id == link_id,
                CalendarEventLink.state != EventLinkState.SYNCED,
            )
            .order_by(CalendarEventLink.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def unlinked(
        self, link_id: uuid.UUID, calendar_id: uuid.UUID, actor: Actor, limit: int
    ) -> list[uuid.UUID]:
        """The calendar's live series and single events made here that the link holds
        no remote object for and that the account's person (`actor`) sees in full by
        the lists' rule (review R13b-1: anything else is never sent)."""
        linked = select(CalendarEventLink.event_id).where(
            CalendarEventLink.link_id == link_id,
            CalendarEventLink.event_id == CalendarEvent.id,
        )
        stmt = (
            select(CalendarEvent.id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.series_id.is_(None),
                CalendarEvent.deleted_at.is_(None),
                ~linked.exists(),
                sight.listed_events_sql(actor),
                sight.full_sql(actor, named=False),
            )
            .order_by(CalendarEvent.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def answers(self, actor: Actor, ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, Response]:
        """The actor's own answer on each of the event rows `ids` she is invited to."""
        stmt = select(Attendee.event_id, Attendee.response).where(
            Attendee.org_id == self.org_id,
            Attendee.event_id.in_(ids),
            Attendee.principal_type == actor.principal.type,
            Attendee.principal_id == actor.principal.id,
        )
        return {row[0]: Response(row[1]) for row in await self.session.execute(stmt)}

    async def full_rows(self, actor: Actor, ids: Sequence[uuid.UUID]) -> set[uuid.UUID]:
        """Which of the event rows `ids` the actor sees in full by the lists' rule
        (`sight.of(..., named=False)` is `FULL`: never by admin power)."""
        stmt = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.id.in_(ids),
            sight.listed_events_sql(actor),
            sight.full_sql(actor, named=False),
        )
        return set((await self.session.scalars(stmt)).all())

    async def add_event_link(self, row: CalendarEventLink) -> CalendarEventLink:
        self.session.add(row)
        await self.session.flush()
        return row

    async def delete_event_link(self, row: CalendarEventLink) -> None:
        await self.session.delete(row)
        await self.session.flush()

    async def add_conflict(self, row: CalendarSyncConflict) -> None:
        self.session.add(row)
        await self.session.flush()

    async def purge_tombstones(self, event_id: uuid.UUID, *, with_series: bool = False) -> None:
        """Deletes outright the tombstones of the series' overrides (and, `with_series`,
        the series' own once it is a tombstone): a linked calendar keeps none once the
        provider holds the deletion (re-check M10a: tombstones of a mirror pile up). Their
        copies' event links locked (re-check RC16-2) and their remote objects kept first
        (task 16, review R16-1; the deletion's mark woke the copies' accounts)."""
        gone = CalendarEvent.series_id == event_id
        if with_series:
            gone = or_(gone, CalendarEvent.id == event_id)
        kept = RemoteDeletionRepository(self.session, self.org_id)
        await kept.hold_copies_of(and_(gone, CalendarEvent.deleted_at.is_not(None)))
        await kept.keep_copies_of(and_(gone, CalendarEvent.deleted_at.is_not(None)))
        await self.session.execute(
            delete(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                gone,
                CalendarEvent.deleted_at.is_not(None),
            )
            .execution_options(synchronize_session=False)
        )

    async def unsettled(
        self,
        link_ids: Sequence[uuid.UUID],
        left: Sequence[uuid.UUID],
        calendar_ids: Sequence[uuid.UUID],
        actor: Actor,
    ) -> bool:
        """Whether something of these links waits to be sent that a round did not
        leave on purpose (`left`, event ids): an event link not `synced`, or an event
        made here with none yet that the person sees in full (review R13b-10: marked
        or made while the round ran)."""
        others = CalendarEvent.id != all_(literal(list(left), ARRAY(CalendarEvent.id.type)))
        marked = select(CalendarEventLink.id).where(
            CalendarEventLink.org_id == self.org_id,
            CalendarEventLink.link_id.in_(link_ids),
            CalendarEventLink.state != EventLinkState.SYNCED,
            CalendarEventLink.event_id != all_(literal(list(left), ARRAY(CalendarEvent.id.type))),
        )
        linked = select(CalendarEventLink.event_id).where(
            CalendarEventLink.link_id.in_(link_ids),
            CalendarEventLink.event_id == CalendarEvent.id,
        )
        made = select(CalendarEvent.id).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.calendar_id.in_(calendar_ids),
            CalendarEvent.series_id.is_(None),
            CalendarEvent.deleted_at.is_(None),
            ~linked.exists(),
            others,
            sight.listed_events_sql(actor),
            sight.full_sql(actor, named=False),
        )
        return bool(await self.session.scalar(select(or_(marked.exists(), made.exists()))))
