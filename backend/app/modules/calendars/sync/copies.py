"""Mirror copies, so a person's invitations show in her linked calendar (plan M10
task 16, decision 15, I17).

- An account's copy target (`calendar_account.copy_link_id`, a `two_way` link of it,
  `copy_target.py`) receives a copy of every event she organises or is invited to (and
  did not decline), sees in full by the lists' rule (`sight.listed_events_sql` ∧
  `full_sql(named=False)`, never admin power, review R13b-1) and that lies in no
  calendar of that account (`due_for`). A copy is an event link with `copy` set,
  made `pending` under our remote id (`CalendarEventLink.remote_id_for`, the event's id
  and a generation) before it is first sent, like an event made here (I13).
- What goes (`copy_rows`): the event as she sees it (`local.rows_of`: an override she
  does not see in full is an EXDATE) without attendees, her answer or an outside
  organiser (the system's people never reach a provider as addresses), with the
  address of the event here (`HERD_PUBLIC_URL`, `/calendar?event=<id>`) at the end of
  its text. Only outwards: the state here wins.
- Read back (`pull_copy`, I17): known by its remote id, a copy never becomes an event
  of the mirrored calendar and never a conflict. A remote change is overwritten (the
  event link marked `partial`, so the push sends it again `If-Match` the remote
  ETag). Deleted there: for an invitee that is her decline
  (`InvitationService.respond`, the organiser told as for any decline), and the
  copy's event link goes; an organiser's copy stays deleted (`withdrawn`, its hash
  kept) until the event changes, then it is made anew under the next generation
  (`push.py`, `takes_place_again`).
- A copy no longer due (declined, no longer in full sight, deleted, the target
  changed) is deleted remotely by the next push; its event link goes with no tombstone
  purged (the event lives in another calendar).
- A remote event whose UID names an event of another calendar she takes part in
  (`link_matched`, `linking.match`) is linked to it as a copy (its own remote id,
  never ours) instead of becoming a second event; such a link is never sent nor
  deleted remotely (it is not our object), only kept while she takes part and taken
  as her decline when deleted there.
"""

import uuid
from dataclasses import replace
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.config import get_settings
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.ical.drafts import MAX_DESCRIPTION, Content, EventDraft
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync import canonical, linking
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.copy_repository import CopyRepository
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import Rows, rows_of
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

MAX_AGE = timedelta(days=365)  # copies of events that ended longer ago are not made
DECLINED = "copy_declined"
KEPT_DELETED = "copy_deleted"
OVERWRITTEN = "copy_overwritten"
LINKED = "linked"


def is_copy(link: CalendarEventLink) -> bool:
    """A copy (never an event of the mirrored calendar)."""
    return link.copy


def ours(link: CalendarEventLink) -> bool:
    """A copy made here (our remote id), as against a remote event linked by its UID."""
    return link.remote_id == CalendarEventLink.remote_id_for(link.event_id, link.generation)


def reference(event_id: uuid.UUID) -> str | None:
    base = get_settings().public_url
    return f"{base.rstrip('/')}/calendar?event={event_id}" if base else None


def copy_draft(draft: EventDraft, event_id: uuid.UUID) -> EventDraft:
    """The draft as a copy carries it: no attendees, no answer, no outside organiser,
    the event's address here at the end of its text."""
    said = reference(event_id)

    def bare(content: Content) -> Content:
        text = content.description
        if said is not None:
            room = MAX_DESCRIPTION - len(said) - 2
            text = f"{text[:room]}\n\n{said}" if text else said
        return replace(content, attendees=(), own=None, description=text)

    return replace(
        draft,
        content=bare(draft.content),
        organiser=None,
        alarms=(),
        overrides=tuple(replace(o, content=bare(o.content)) for o in draft.overrides),
    )


async def due_for(
    session: AsyncSession, actor: Actor, account_id: uuid.UUID, now: datetime, limit: int
) -> list[uuid.UUID]:
    """The events the account's copy target lacks a copy of (at most `limit`)."""
    if limit <= 0:
        return []
    return await CopyRepository(session, actor.org_id).due(actor, account_id, now - MAX_AGE, limit)


async def copy_rows(
    session: AsyncSession, actor: Actor, event_id: uuid.UUID, *, target: bool
) -> Rows | None:
    """The copy as it goes to the target (`target`: its link still is one); None when
    it is no longer due there."""
    if not target or not await CopyRepository(session, actor.org_id).takes_part(actor, event_id):
        return None
    rows = await rows_of(session, actor, event_id, busy_only=False)
    if rows is None:
        return None
    draft = copy_draft(rows.draft, event_id)
    return Rows(rows.master, rows.overrides, draft, canonical.draft_hash(draft))


async def is_target(session: AsyncSession, org_id: uuid.UUID, link_id: uuid.UUID) -> bool:
    return await CopyRepository(session, org_id).is_target(link_id)


async def involved(session: AsyncSession, actor: Actor, event_id: uuid.UUID) -> bool:
    """A linked remote event stays linked while she takes part (declined too)."""
    return await CopyRepository(session, actor.org_id).takes_part(actor, event_id, declined=True)


async def settle_linked(
    session: AsyncSession, actor: Actor, repo: EventLinkRepository, known: CalendarEventLink
) -> None:
    """A remote event linked by its UID, judged by a push: kept while she takes part,
    else its event link goes (nothing is sent: it is not our object)."""
    if await involved(session, actor, known.event_id):
        known.state = EventLinkState.SYNCED
        known.version += 1
    else:
        await repo.delete_event_link(known)


def takes_place_again(known: CalendarEventLink, rows: Rows) -> bool:
    """A copy withdrawn (by its person, or cancelled here) is made anew once the event
    changed since."""
    return rows.hash != known.content_hash


async def pull_copy(
    r: Round, session: AsyncSession, actor: Actor, known: CalendarEventLink, item: RemoteItem
) -> None:
    """A copy read back: never an event, never a conflict."""
    r.counts["copy"] += 1
    if item.deleted:
        await _deleted_there(r, session, actor, known)
        return
    if item.etag is not None and item.etag == known.etag:
        return
    known.etag = item.etag
    if not ours(known):
        known.organiser_is_self = item.organiser_is_self
        return
    assert item.draft is not None
    if known.withdrawn or canonical.draft_hash(item.draft) != known.content_hash:
        known.withdrawn = False  # back there (restored): written over as any change
        known.partial = True  # sent again whatever its hash says (`push_read.read`)
        if known.state != EventLinkState.PENDING:
            known.state = EventLinkState.DIRTY
        known.version += 1
        r.counts[OVERWRITTEN] += 1


async def _deleted_there(
    r: Round, session: AsyncSession, actor: Actor, known: CalendarEventLink
) -> None:
    if known.withdrawn:
        return  # deleted there already: nothing new
    row = await SyncRepository(session, actor.org_id).event_row(known.event_id)
    organises = (
        row is not None
        and row.organizer_type == actor.principal.type
        and row.organizer_id == actor.principal.id
    )
    if organises and ours(known):
        known.withdrawn, known.etag = True, None
        known.state = EventLinkState.SYNCED
        known.version += 1
        r.counts[KEPT_DELETED] += 1
        return
    if row is not None and row.deleted_at is None:
        mine = await AttendeeRepository(session, actor.org_id).mine(row.id, actor.principal)
        if mine is not None and mine.response != Response.DECLINED:
            await InvitationService(session).respond(
                actor, row.id, Response.DECLINED, version=row.version
            )
            r.counts[DECLINED] += 1
    await EventLinkRepository(session, actor.org_id).delete_event_link(known)


async def link_matched(
    r: Round, session: AsyncSession, actor: Actor, link: LinkInfo, item: RemoteItem
) -> bool:
    """A new remote event whose UID names an event she takes part in, linked to it as
    a copy; whether it was."""
    event_id = await linking.match(session, actor, link, item)
    if event_id is None:
        return False
    assert item.draft is not None
    await EventLinkRepository(session, actor.org_id).add_event_link(
        CalendarEventLink(
            org_id=actor.org_id,
            link_id=link.id,
            event_id=event_id,
            remote_id=item.remote_id,
            etag=item.etag,
            content_hash=canonical.draft_hash(item.draft),
            organiser_is_self=item.organiser_is_self,
            copy=True,
            state=EventLinkState.SYNCED,
            version=1,
        )
    )
    r.counts[LINKED] += 1
    return True
