"""Who writes events in a calendar that is filled from elsewhere (plan M10 tasks 8b and
13b, review M10b-A-4/A-5); `event_writes.require_writable` and `EventService.create`
ask `write_refusal`.

- `local`: anyone with `calendar.write` (judged elsewhere).
- `subscription`: nobody (its fetch alone fills it).
- `external` (a linked calendar): only through a `two_way` link that is `ok` (a link
  `too_large` or `gone` is no longer sent: what was written would stay here alone and
  its deletions pin their tombstones; `details.state`), and only by the link's
  person: an event there goes to her provider as hers, with its guests invited in her
  name, so nobody else writes there, an admin on the named way included
  (`details.reason` `linked_elsewhere`). Whose link it is is judged first: anyone else
  learns nothing of its mode or state (re-check RC-M10b-4). Her own reminders stay hers to set
  (`ReminderService`, not asked here).

Every refusal is 409 `calendar.read_only`.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import Conflict
from app.core.principal import PrincipalType
from app.modules.calendars.models import CalendarKind
from app.modules.calendars.repository import CalendarRepository
from app.modules.calendars.sync.models import LinkMode, LinkStatus
from app.modules.calendars.sync.repository import SyncRepository

LINKED_ELSEWHERE = "linked_elsewhere"


def read_only(details: dict[str, str] | None = None) -> Conflict:
    """A calendar whose events nobody (or not this actor) writes here."""
    return Conflict(
        "The calendar is filled from elsewhere", code="calendar.read_only", details=details
    )


async def write_refusal(
    session: AsyncSession, actor: Actor, calendar_id: uuid.UUID
) -> Conflict | None:
    """Why the actor writes no events in the calendar (409 `calendar.read_only`), or
    None: a `local` one is written by anyone with `calendar.write`; a linked one
    (`external`) only through a `two_way` link that is `ok` (review M10b-A-5: a link
    `too_large` or `gone` is no longer sent, `details.state`) and only by the
    link's person (M10b-A-4: an event there goes to her provider in her name; an admin
    on the named way too, `details.reason` `linked_elsewhere`); any other kind never."""
    kind = await CalendarRepository(session, actor.org_id).kind_of(calendar_id)
    if kind in (CalendarKind.LOCAL, None):
        return None
    if kind is not CalendarKind.EXTERNAL:
        return read_only()
    link = await SyncRepository(session, actor.org_id).link_of(calendar_id)
    if link is None:
        return read_only()
    if actor.principal.type != PrincipalType.USER or actor.principal.id != link[2]:
        return read_only({"reason": LINKED_ELSEWHERE})  # before anything of her link
    if link[0] != LinkMode.TWO_WAY:
        return read_only()
    if link[1] != LinkStatus.OK:
        return read_only({"state": link[1].value})
    return None
