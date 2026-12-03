"""The SQL of mirror copies (plan M10 task 16, decision 15, I17): which events a
person takes part in and sees in full (a series or single event she organises or is
invited to, or one occurrence, an override, she alone is invited to: review R16-12),
which of them an account's copy target still lacks, which accounts copy an event, and
an event a remote UID names. Scoped by the organisation; sight only by the lists'
rule (`sight.listed_events_sql` ∧ `sight.full_sql(named=False)`: never by admin power,
review R13b-1)."""

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, and_, exists, or_, select, union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.actor import Actor
from app.core.principal import PrincipalType
from app.modules.calendars import sight
from app.modules.calendars.attendee_models import CalendarEventAttendee as Attendee
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent, EventStatus
from app.modules.calendars.models import Calendar
from app.modules.calendars.sync.models import (
    CalendarAccount,
    CalendarEventLink,
    CalendarLink,
    LinkMode,
)


def organises(actor: Actor) -> ColumnElement[bool]:
    return and_(
        CalendarEvent.organizer_type == actor.principal.type,
        CalendarEvent.organizer_id == actor.principal.id,
    )


def invited(actor: Actor, *, declined: bool) -> ColumnElement[bool]:
    """She has an attendee row on the event row (`declined` False: one she did not
    decline)."""
    mine = [
        Attendee.event_id == CalendarEvent.id,
        Attendee.principal_type == actor.principal.type,
        Attendee.principal_id == actor.principal.id,
    ]
    if not declined:
        mine.append(Attendee.response != Response.DECLINED)
    return exists().where(*mine)


_HELD = aliased(CalendarEvent, name="held_there")  # made once (module review M10a)
_SERIES = aliased(CalendarEvent, name="copied_series")


def alone(actor: Actor) -> ColumnElement[bool]:
    """The override's live series is neither organised by her nor holds an attendee
    row of hers: the occurrence is hers alone (review R16-12)."""
    on_series = exists().where(
        Attendee.event_id == _SERIES.id,
        Attendee.principal_type == actor.principal.type,
        Attendee.principal_id == actor.principal.id,
    )
    return exists().where(
        _SERIES.id == CalendarEvent.series_id,
        _SERIES.deleted_at.is_(None),
        or_(
            _SERIES.organizer_type != actor.principal.type,
            _SERIES.organizer_id != actor.principal.id,
        ),
        ~on_series,
    )


def takes_part(actor: Actor, *, declined: bool) -> ColumnElement[bool]:
    """A series or single event she organises or is invited to, or an override she
    alone is invited to (`declined` False: an invitation she did not decline)."""
    return or_(
        and_(
            CalendarEvent.series_id.is_(None),
            or_(organises(actor), invited(actor, declined=declined)),
        ),
        and_(
            CalendarEvent.series_id.is_not(None),
            invited(actor, declined=declined),
            alone(actor),
        ),
    )


def not_held_in(calendar_id: ColumnElement[uuid.UUID] | uuid.UUID) -> ColumnElement[bool]:
    """No live series of the calendar holds the event's UID (review R16-6: an invitation
    that came there by mail, or an event of it: a copy beside it would double it, and
    a CalDAV server would refuse it)."""
    return ~exists().where(
        _HELD.calendar_id == calendar_id,
        _HELD.uid == CalendarEvent.uid,
        _HELD.series_id.is_(None),
        _HELD.deleted_at.is_(None),
    )


def _seen(actor: Actor) -> list[ColumnElement[bool]]:
    """A live row of a calendar not archived she sees in full."""
    return [
        CalendarEvent.org_id == actor.org_id,
        CalendarEvent.deleted_at.is_(None),
        Calendar.archived_at.is_(None),
        sight.listed_events_sql(actor),
        sight.full_sql(actor, named=False),
    ]


def taking_part(actor: Actor) -> ColumnElement[bool]:
    """The rows she organises or holds an attendee row on, found by their indexes
    (`ix_calendar_event_organizer`, `ix_calendar_event_attendee_principal`): where the
    copies due start, so their statement never walks the event table (review
    M10b-A-3). `takes_part` then judges each."""
    ids = union(
        select(CalendarEvent.id).where(
            CalendarEvent.organizer_id == actor.principal.id,
            CalendarEvent.organizer_type == actor.principal.type,
            CalendarEvent.deleted_at.is_(None),
        ),
        select(Attendee.event_id).where(
            Attendee.principal_id == actor.principal.id,
            Attendee.principal_type == actor.principal.type,
        ),
    ).cte("taking_part")
    return CalendarEvent.id.in_(select(ids.c.id))


class CopyRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def due(
        self, actor: Actor, account_id: uuid.UUID, since: datetime, limit: int
    ) -> list[uuid.UUID]:
        """The events she takes part in (`takes_part`, not declined), sees in full and
        that take place, that a run's write left free to go out (`copy_out`, I18, task
        19), not ended before `since`, that lie in no calendar
        of the account, have no event link in any of its links and whose UID no live
        series of the target's calendar holds."""
        of_account = select(CalendarLink.calendar_id).where(
            CalendarLink.org_id == self.org_id, CalendarLink.account_id == account_id
        )
        target = (
            select(CalendarLink.calendar_id)
            .join(CalendarAccount, CalendarAccount.copy_link_id == CalendarLink.id)
            .where(CalendarAccount.id == account_id)
            .scalar_subquery()
        )
        linked = (
            select(CalendarEventLink.id)
            .join(CalendarLink, CalendarLink.id == CalendarEventLink.link_id)
            .where(
                CalendarLink.account_id == account_id,
                CalendarEventLink.event_id == CalendarEvent.id,
            )
        )
        stmt = (
            select(CalendarEvent.id)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                taking_part(actor),
                *_seen(actor),
                CalendarEvent.status != EventStatus.CANCELLED,
                CalendarEvent.copy_out.is_(True),
                CalendarEvent.calendar_id.not_in(of_account),
                ~linked.exists(),
                not_held_in(target),
                takes_part(actor, declined=False),
                or_(CalendarEvent.recurs_until.is_(None), CalendarEvent.recurs_until >= since),
            )
            .order_by(CalendarEvent.id)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def takes_part(
        self,
        actor: Actor,
        event_id: uuid.UUID,
        *,
        declined: bool = False,
        beside: uuid.UUID | None = None,
        out: bool = False,
    ) -> bool:
        """Whether a copy of the event is still hers to have: she takes part
        (`takes_part`; a decline counts only with `declined`), sees it in full, (with
        `beside`, the target's calendar) no live series there holds its UID and (with
        `out`, a copy made here) a run's write left it free to go out (`copy_out`, I18,
        task 19)."""
        stmt = (
            select(CalendarEvent.id)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                *_seen(actor),
                CalendarEvent.id == event_id,
                takes_part(actor, declined=declined),
                *([not_held_in(beside)] if beside is not None else []),
                *([CalendarEvent.copy_out.is_(True)] if out else []),
            )
        )
        return await self.session.scalar(stmt) is not None

    async def match(self, actor: Actor, link_id: uuid.UUID, uid: str) -> uuid.UUID | None:
        """An event with the remote event's UID outside her linked calendars that she
        takes part in (organises, or is invited to, declined too) and sees in full,
        and that the link holds no event link of yet (review R16-7)."""
        held = select(CalendarEventLink.id).where(
            CalendarEventLink.link_id == link_id, CalendarEventLink.event_id == CalendarEvent.id
        )
        linked = (
            select(CalendarLink.calendar_id)
            .join(CalendarAccount, CalendarAccount.id == CalendarLink.account_id)
            .where(
                CalendarLink.org_id == self.org_id, CalendarAccount.user_id == actor.principal.id
            )
        )
        stmt = (
            select(CalendarEvent.id)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                *_seen(actor),
                CalendarEvent.series_id.is_(None),
                CalendarEvent.uid == uid,
                CalendarEvent.calendar_id.not_in(linked),
                ~held.exists(),
                or_(organises(actor), invited(actor, declined=True)),
            )
            .order_by(CalendarEvent.id)
            .limit(1)
        )
        found: uuid.UUID | None = await self.session.scalar(stmt)
        return found

    async def target_calendar(self, link_id: uuid.UUID) -> uuid.UUID | None:
        """The link's calendar while the link is its account's copy target and
        `two_way`, else None."""
        stmt = select(CalendarLink.calendar_id).where(
            CalendarLink.org_id == self.org_id,
            CalendarLink.id == link_id,
            CalendarLink.mode == LinkMode.TWO_WAY,
            exists().where(
                CalendarAccount.id == CalendarLink.account_id,
                CalendarAccount.copy_link_id == CalendarLink.id,
            ),
        )
        found: uuid.UUID | None = await self.session.scalar(stmt)
        return found

    async def is_target(self, link_id: uuid.UUID) -> bool:
        return await self.target_calendar(link_id) is not None

    async def copying_accounts(self, event_id: uuid.UUID) -> list[uuid.UUID]:
        """The accounts with a copy target whose person organises the series (or
        single event) or is invited to it or one of its overrides, by id (the outbox
        handler wakes them: a copy may be due)."""
        rows = (CalendarEvent.id == event_id) | (CalendarEvent.series_id == event_id)
        organiser = select(CalendarEvent.organizer_id).where(
            CalendarEvent.org_id == self.org_id,
            CalendarEvent.id == event_id,
            CalendarEvent.organizer_type == PrincipalType.USER,
        )
        attendees = (
            select(Attendee.principal_id)
            .join(CalendarEvent, CalendarEvent.id == Attendee.event_id)
            .where(
                Attendee.org_id == self.org_id,
                rows,
                Attendee.principal_type == PrincipalType.USER,
            )
        )
        people = union(organiser, attendees).subquery()
        stmt = (
            select(CalendarAccount.id)
            .where(
                CalendarAccount.org_id == self.org_id,
                CalendarAccount.copy_link_id.is_not(None),
                CalendarAccount.user_id.in_(select(people.c[0])),
            )
            .order_by(CalendarAccount.id)
        )
        return list((await self.session.scalars(stmt)).all())
