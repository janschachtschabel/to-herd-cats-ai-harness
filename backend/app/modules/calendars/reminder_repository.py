"""SQL for reminders (plan M10 decision 8). Scoped by the organisation, except where the
due loop takes the next due reminder of any organisation (`claim_due`, as automations'
`claim_due` does); a reminder found that way is read on in its own organisation."""

import uuid
from collections.abc import Collection, Iterable, Sequence
from datetime import datetime

from sqlalchemy import Select, delete, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.calendars import sight
from app.modules.calendars.attendee_models import CalendarEventAttendee, Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.reminder_models import CalendarEventReminder as Reminder
from app.modules.users.models import User


def due_query(now: datetime, skip: Collection[uuid.UUID]) -> Select[Reminder]:
    """The most overdue reminder due at `now`, by `next_at` alone (the partial index
    `ix_calendar_event_reminder_due` hands them in that order, no sort), locked; one
    another worker holds is passed over (`SKIP LOCKED`)."""
    stmt = (
        select(Reminder)
        .where(Reminder.next_at <= now)
        .order_by(Reminder.next_at)
        .limit(1)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    return stmt.where(Reminder.id.not_in(list(skip))) if skip else stmt


async def claim_due(
    session: AsyncSession, now: datetime, skip: Collection[uuid.UUID] = ()
) -> Reminder | None:
    """`due_query`'s reminder, locked until the caller's transaction ends; one fired
    meanwhile is no longer due when the lock is taken (the row is read again under
    it). `skip`: reminders to pass over (held or failed in this round)."""
    found: Reminder | None = await session.scalar(due_query(now, skip))
    return found


async def claim_failed(
    session: AsyncSession, reminder_id: uuid.UUID, due_at: datetime
) -> Reminder | None:
    """The reminder whose firing failed, locked, if it is still due at `due_at` as it
    was and no other worker holds it (`SKIP LOCKED`)."""
    stmt = (
        select(Reminder)
        .where(Reminder.id == reminder_id, Reminder.next_at == due_at)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    found: Reminder | None = await session.scalar(stmt)
    return found


class ReminderRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    def _of(self, event_ids: Collection[uuid.UUID]) -> Select[Reminder]:
        return select(Reminder).where(
            Reminder.org_id == self.org_id, Reminder.event_id.in_(list(event_ids))
        )

    async def minutes_of(self, event_id: uuid.UUID, user_id: uuid.UUID) -> list[int]:
        """The person's reminders of the event row, by minutes."""
        stmt = (
            select(Reminder.minutes)
            .where(
                Reminder.org_id == self.org_id,
                Reminder.event_id == event_id,
                Reminder.user_id == user_id,
            )
            .order_by(Reminder.minutes)
        )
        return list((await self.session.scalars(stmt)).all())

    async def held(
        self, event_ids: Collection[uuid.UUID], user_id: uuid.UUID
    ) -> dict[uuid.UUID, list[int]]:
        """The person's reminders of each event row (by minutes), in one statement."""
        found: dict[uuid.UUID, list[int]] = {event_id: [] for event_id in event_ids}
        if not event_ids:
            return found
        stmt = (
            select(Reminder.event_id, Reminder.minutes)
            .where(
                Reminder.org_id == self.org_id,
                Reminder.event_id.in_(list(event_ids)),
                Reminder.user_id == user_id,
            )
            .order_by(Reminder.event_id, Reminder.minutes)
        )
        for event_id, minutes in (await self.session.execute(stmt)).all():
            found[event_id].append(minutes)
        return found

    async def replace(
        self, event_id: uuid.UUID, user_id: uuid.UUID, minutes: Iterable[int]
    ) -> None:
        """The person's reminders of the event row become `minutes`: those whose
        minutes stay are kept as they are (with the occurrence they last reminded of, so
        it does not fire again: review M10 task 6, R6-1), the others go, new ones come
        (not yet due: `reminder_schedule.reschedule` reckons them)."""
        wanted = set(minutes)
        await self.session.execute(
            delete(Reminder)
            .where(
                Reminder.org_id == self.org_id,
                Reminder.event_id == event_id,
                Reminder.user_id == user_id,
                Reminder.minutes.not_in(list(wanted)) if wanted else true(),
            )
            .execution_options(synchronize_session="fetch")
        )
        kept = set(await self.minutes_of(event_id, user_id))
        self.session.add_all(
            Reminder(org_id=self.org_id, event_id=event_id, user_id=user_id, minutes=m)
            for m in sorted(wanted - kept)
        )
        await self.session.flush()

    async def remove(self, event_ids: Collection[uuid.UUID], user_id: uuid.UUID) -> None:
        if not event_ids:
            return
        await self.session.execute(
            delete(Reminder)
            .where(
                Reminder.org_id == self.org_id,
                Reminder.event_id.in_(list(event_ids)),
                Reminder.user_id == user_id,
            )
            .execution_options(synchronize_session="fetch")
        )

    async def delete(self, reminder: Reminder) -> None:
        await self.session.delete(reminder)
        await self.session.flush()

    async def copy(
        self, source_id: uuid.UUID, target_id: uuid.UUID
    ) -> set[tuple[uuid.UUID, datetime]]:
        """Every reminder of `source` (with the occurrence it last reminded of) onto
        `target`, which has none; the people and occurrences reminded of so carried.
        `source`'s are locked first (as `lock_of_events`), so a write holds them before
        it touches their notifications, as the firing does (no cycle)."""
        carried: set[tuple[uuid.UUID, datetime]] = set()
        for reminder in await self.lock_of_events([source_id]):
            if reminder.reminded_for is not None:
                carried.add((reminder.user_id, reminder.reminded_for))
            self.session.add(
                Reminder(
                    org_id=self.org_id,
                    event_id=target_id,
                    user_id=reminder.user_id,
                    minutes=reminder.minutes,
                    reminded_for=reminder.reminded_for,
                )
            )
        await self.session.flush()
        return carried

    async def lock_of_events(self, event_ids: Collection[uuid.UUID]) -> list[Reminder]:
        """Every reminder of the event rows, locked (waiting for a firing that holds
        one) and read afresh, by id."""
        if not event_ids:
            return []
        stmt = (
            self._of(event_ids)
            .order_by(Reminder.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def all_day_reminded(self, calendar_id: uuid.UUID) -> list[CalendarEvent]:
        """The calendar's live all-day rows that hold reminders, by id."""
        held = select(Reminder.id).where(Reminder.event_id == CalendarEvent.id).exists()
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.calendar_id == calendar_id,
                CalendarEvent.all_day.is_(True),
                CalendarEvent.deleted_at.is_(None),
                held,
            )
            .order_by(CalendarEvent.id)
        )
        return list((await self.session.scalars(stmt)).all())

    async def answered(
        self, event_ids: Collection[uuid.UUID], user_id: uuid.UUID, response: Response
    ) -> list[uuid.UUID]:
        """Those of the event rows on which the person's answer is `response`."""
        if not event_ids:
            return []
        stmt = select(CalendarEventAttendee.event_id).where(
            CalendarEventAttendee.org_id == self.org_id,
            CalendarEventAttendee.event_id.in_(list(event_ids)),
            CalendarEventAttendee.principal_type == PrincipalType.USER,
            CalendarEventAttendee.principal_id == user_id,
            CalendarEventAttendee.response == response,
        )
        return list((await self.session.scalars(stmt)).all())

    async def hold_keys(self, reminder: Reminder) -> bool:
        """The reminder's event row and person held against deletion (`FOR KEY SHARE`,
        what the notification's foreign keys take anyway), never waiting: False when
        another transaction holds either against it (a deletion, a key change). Event
        writes lock their rows `FOR NO KEY UPDATE`, which does not hold them (review M10
        task 6, R6-2)."""
        stmt = (
            select(CalendarEvent.id)
            .join(User, User.id == reminder.user_id)
            .where(CalendarEvent.org_id == self.org_id, CalendarEvent.id == reminder.event_id)
            .with_for_update(read=True, key_share=True, skip_locked=True, of=(CalendarEvent, User))
        )
        return await self.session.scalar(stmt) is not None

    async def sees(self, reminder: Reminder) -> bool:
        """Whether the reminder's person still sees its event row by the lists' rule
        (`sight.person_lists_sql`): live, in a calendar that is not archived."""
        stmt = (
            select(CalendarEvent.id)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .join(User, User.id == reminder.user_id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.id == reminder.event_id,
                CalendarEvent.deleted_at.is_(None),
                Calendar.archived_at.is_(None),
                sight.person_lists_sql(),
            )
        )
        return await self.session.scalar(stmt) is not None

    async def events(
        self, event_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[CalendarEvent, str]]:
        """The event rows (tombstones too) with their calendar's zone, by id, as stored
        now: read after their reminders are locked, so a write that held those locks and
        committed meanwhile shows, not the rows as the session first held them (review
        M10a-A-5; the session's own changes are flushed before)."""
        if not event_ids:
            return {}
        stmt = (
            select(CalendarEvent, Calendar.time_zone)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(CalendarEvent.org_id == self.org_id, CalendarEvent.id.in_(list(event_ids)))
            .execution_options(populate_existing=True)
        )
        return {row[0].id: (row[0], row[1]) for row in (await self.session.execute(stmt)).all()}
