"""Mirror copies, so a person's invitations show in her linked calendar (plan M10
task 16, decision 15, I17).

- An account's copy target (`calendar_account.copy_link_id`, a `two_way` link of it,
  `copy_target.py`) receives a copy of every event she organises or is invited to (and
  did not decline; one occurrence she alone is invited to, an override, as a single
  event of its own: its own remote id and `occurrence_uid`, review R16-12), sees in
  full by the lists' rule (`sight.listed_events_sql` ∧ `full_sql(named=False)`, never
  admin power, review R13b-1) and that lies in no calendar of that account
  (`due_for`). A copy is an event link with `copy` set,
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
- A remote event in the copy target whose UID names an event outside her linked
  calendars that she takes part in (`link_matched`, `linking.match`) is linked to it
  as a copy (its own remote id, never ours: `copy_ours` false) instead of becoming a
  second event; such a link is never sent nor deleted remotely (it is not our
  object), only kept while she takes part (once she no longer does, the link's token
  is forgotten and the object read as an event, review R16-7); deleted there, it only
  loses its link (review R16-8).
"""

import uuid
from dataclasses import replace
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.config import get_settings
from app.core.errors import AppError, Conflict
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical.drafts import MAX_DESCRIPTION, Content, EventDraft
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync import canonical, linking
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.copy_repository import CopyRepository
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import Rows, Unreadable, rows_of
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

MAX_AGE = timedelta(days=365)  # copies of events that ended longer ago are not made
DECLINED = "copy_declined"
DECLINE_LATER = "copy_decline_later"  # a concurrent write: read again next round
DECLINE_REFUSED = "copy_decline_refused"
KEPT_DELETED = "copy_deleted"
OVERWRITTEN = "copy_overwritten"
LINKED = "linked"


def ours(link: CalendarEventLink) -> bool:
    """A copy made here (stored, `copy_ours`: never read from the remote id's form,
    review R16-17), as against a remote event linked by its UID."""
    return link.copy_ours


def reference(event_id: uuid.UUID) -> str | None:
    base = get_settings().public_url
    return f"{base.rstrip('/')}/calendar?event={event_id}" if base else None


def occurrence_uid(event_id: uuid.UUID) -> str:
    """The UID of one occurrence's copy (review R16-12): never its series', which
    another copy of it or the invitation by mail may hold there."""
    return f"occurrence-{event_id}"


def copy_draft(draft: EventDraft, event_id: uuid.UUID, *, occurrence: bool = False) -> EventDraft:
    """The draft as a copy carries it: no attendees, no answer, no outside organiser,
    the event's address here at the end of its text; one occurrence (`occurrence`, an
    override copied alone) under a UID of its own."""
    said = reference(event_id)

    def bare(content: Content) -> Content:
        text = content.description
        if said is not None:
            room = MAX_DESCRIPTION - len(said) - 2
            text = f"{text[:room]}\n\n{said}" if text else said
        return replace(content, attendees=(), own=None, description=text)

    return replace(
        draft,
        uid=occurrence_uid(event_id) if occurrence else draft.uid,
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
    session: AsyncSession, actor: Actor, event_id: uuid.UUID, *, target: uuid.UUID | None
) -> Rows | None:
    """The copy as it goes to the target (`target`: the link's calendar while the link
    still is one); None when it is no longer due there (also once a live series of the
    target's calendar holds its UID, review R16-6)."""
    if target is None:
        return None
    repo = CopyRepository(session, actor.org_id)
    if not await repo.takes_part(actor, event_id, beside=target, out=True):
        return None
    rows = await rows_of(session, actor, event_id, busy_only=False)
    if rows is None:
        return None
    draft = copy_draft(rows.draft, event_id, occurrence=rows.master.series_id is not None)
    return Rows(rows.master, rows.overrides, draft, canonical.draft_hash(draft))


async def target_calendar(
    session: AsyncSession, org_id: uuid.UUID, link_id: uuid.UUID
) -> uuid.UUID | None:
    return await CopyRepository(session, org_id).target_calendar(link_id)


async def involved(session: AsyncSession, actor: Actor, event_id: uuid.UUID) -> bool:
    """A linked remote event stays linked while she takes part (declined too)."""
    return await CopyRepository(session, actor.org_id).takes_part(actor, event_id, declined=True)


async def settle_linked(
    session: AsyncSession, actor: Actor, repo: EventLinkRepository, known: CalendarEventLink
) -> None:
    """A remote event linked by its UID, judged by a push: kept while she takes part,
    else its event link goes (nothing is sent: it is not our object) and the link
    forgets its token, so the next round reads the remote object as an event of its
    calendar (review R16-7: never lost behind a link)."""
    if await involved(session, actor, known.event_id):
        known.state = EventLinkState.SYNCED
        known.version += 1
        return
    link_id = known.link_id
    await repo.delete_event_link(known)
    row = await SyncRepository(session, actor.org_id).link(link_id)
    if row is not None:
        row.sync_token, row.sync_page = None, None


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


async def withdraw(
    session: AsyncSession,
    org_id: uuid.UUID,
    link: LinkInfo,
    account_id: uuid.UUID,
    known: CalendarEventLink,
) -> None:
    """A copy no longer due, judged by a push: its remote object kept to delete
    (`remote_deletion_models.py`; none for one deleted there already) and its event
    link gone, in the transaction that judged it, before anything is sent (review
    R16-2: our own deletion read back is never taken as hers)."""
    if not known.withdrawn:
        await RemoteDeletionRepository(session, org_id).keep_one(known, account_id, link.remote_id)
    await EventLinkRepository(session, org_id).delete_event_link(known)


async def _still_due(session: AsyncSession, actor: Actor, known: CalendarEventLink) -> bool:
    try:
        target = await target_calendar(session, actor.org_id, known.link_id)
        return await copy_rows(session, actor, known.event_id, target=target) is not None
    except Unreadable:
        return False


async def _deleted_there(
    r: Round, session: AsyncSession, actor: Actor, known: CalendarEventLink
) -> None:
    """A copy deleted at the provider. One linked by its UID (not ours) only loses its
    link (review R16-8). Ours, still due: the organiser's stays deleted, an invitee's
    deletion is her decline (review R16-2: only while the copy is still due at this
    link); no longer due, its link goes."""
    links = EventLinkRepository(session, actor.org_id)
    if known.withdrawn:
        return  # deleted there already: nothing new
    if not ours(known) or not await _still_due(session, actor, known):
        await links.delete_event_link(known)
        return
    row = await SyncRepository(session, actor.org_id).event_row(known.event_id)
    assert row is not None  # still due
    if row.organizer_type == actor.principal.type and row.organizer_id == actor.principal.id:
        known.withdrawn, known.etag = True, None
        known.state = EventLinkState.SYNCED
        known.version += 1
        r.counts[KEPT_DELETED] += 1
        return
    if not await _declined(r, session, actor, row):
        r.read_again.add(known.link_id)  # the item stays for the next round
        return
    await links.delete_event_link(known)


async def _declined(r: Round, session: AsyncSession, actor: Actor, row: CalendarEvent) -> bool:
    """Her decline, in a savepoint of its own (review R16-4): a refusal of it is
    counted and taken as nothing to decline; a concurrent write (409) leaves it to be
    read again (False)."""
    try:
        async with session.begin_nested():
            await InvitationService(session).respond(
                actor, row.id, Response.DECLINED, version=row.version
            )
    except Conflict:
        r.counts[DECLINE_LATER] += 1
        return False
    except AppError:
        r.counts[DECLINE_REFUSED] += 1
        return True
    r.counts[DECLINED] += 1
    return True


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
