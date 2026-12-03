"""One CalDAV calendar object resource = one series (or single event) with its
overrides (plan M10 task 15, RFC 4791 4.1: one UID per resource), written and read
through the iCalendar code of task 7a (`ical.writing`, `ical.reading`); pure.

- `to_ics`: the draft as one VCALENDAR (a VTIMEZONE per zone, the series' VEVENT and
  one per override; DTSTAMP `now`). It carries the external addresses the draft holds,
  never the system's people (decision 15), and ORGANIZER only for an organiser from
  outside (an event made here has none, so no server schedules anything for it: there
  is no scheduling in M10, decision 23).
- `from_ics`/`from_parsed`: the resource's one series, read leniently (`reading.parse`,
  bounded by its counted work; the provider reads a page's bodies in a child process
  under one budget, `ical_bounded.parse_many_bounded`, review R15-1);
  `organiser_is_self` when it names no ORGANIZER or one of her addresses
  (`calendar-user-address-set`, folded), I12. A resource that holds
  no series (no event, an unreadable one, an occurrence alone) is None: it is counted
  and never applied (`provider.RemoteItem`). A read with any problem but `HARMLESS` is
  `lossy` (review M10b-B-2): such an event takes only `busy` here, like Google's.
"""

from collections.abc import Set
from dataclasses import dataclass
from datetime import datetime

from app.modules.calendars.attendee_models import fold_address
from app.modules.calendars.ical import problems, reading, writing
from app.modules.calendars.ical.drafts import EventDraft, ExportEvent

MEDIA_TYPE = "text/calendar; charset=utf-8"


# What a read may pass over without leaving modelled data out (review M10b-B-2): an
# alarm it does not take stays at the server (merged), a sequence capped is ours.
HARMLESS = frozenset({problems.ALARM_UNSUPPORTED, problems.SEQUENCE_CAPPED})


@dataclass(frozen=True, slots=True)
class Read:
    draft: EventDraft
    organiser_is_self: bool
    lossy: bool = False  # the reader left something we model out


def to_ics(draft: EventDraft, *, now: datetime) -> bytes:
    return writing.event_ics(ExportEvent.of(draft, stamp=now), now=now)


def from_ics(data: bytes, *, zone: str, addresses: Set[str]) -> Read | None:
    return from_parsed(reading.parse(data, default_zone=zone, limit=1), addresses)


def from_parsed(parsed: reading.Parsed, addresses: Set[str]) -> Read | None:
    """The resource's one series from what the reader made of it (a page is read in a
    child, `changes.py`)."""
    drafts = [e for e in parsed.events if isinstance(e, EventDraft)]
    if len(drafts) != 1:
        return None
    [draft] = drafts
    lossy = any(code not in HARMLESS for code in parsed.problems)
    return Read(draft, mine(draft, addresses), lossy)


def mine(draft: EventDraft, addresses: Set[str]) -> bool:
    """Whether she organises it: no ORGANIZER, or one of her addresses (I12)."""
    return draft.organiser is None or fold_address(draft.organiser) in addresses
