"""A Google event as the sync engine reads it (plan M10 task 14): pure. What goes out:
`mapping_out.py`; times: `mapping_times.py`.

- One remote object is a series (or single event) with its exceptions (`Group`):
  Google keeps each changed or cancelled occurrence as an event of its own
  (`recurringEventId`, `originalStartTime`), the engine one object by the series' id.
  Its ETag (`group_etag`) is a digest of every part's id, ETag and status, so a change
  of any occurrence is a change of the object.
- `to_local`: a cancelled series is deleted; a changed occurrence is an override (by
  its original start as the series' wall time), a cancelled one an EXDATE; one that
  says what its occurrence says (its times and the series' content: an override
  written back, `mapping_out.reverted`) is none (`held_as`). The UID is
  ours where we sent it (`extendedProperties.private.herdUid`: Google keeps its own
  `iCalUID` for an event made with an id), else Google's `iCalUID`. Content:
  `mapping_content.py` (her answer by the account's `identity`). `organizer.self` says
  whether she organises it (I12). Alarms only when the event names its own
  (`useDefault` false). What cannot be read (no start, a rule the reader does not
  take) is an item without a draft: the engine skips it and never takes it as gone.
- `RemoteItem.lossy` (review R14-3): the read left something out that a send would
  take away: a text or attendee list cut (`mapping_content.Read.lossy`), an exception
  it could not take (an unreadable start, beyond `MAX_OVERRIDES`) or exceptions beyond
  what a read takes (`Group.cut`).
"""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from app.modules.calendars import zones
from app.modules.calendars.attendee_models import EMAIL_MAX
from app.modules.calendars.ical.drafts import (
    MAX_ALARM_MINUTES,
    MAX_ALARMS,
    MAX_OVERRIDES,
    MAX_UID,
    Content,
    EventDraft,
    OverrideDraft,
)
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_rule import SeriesInvalid
from app.modules.calendars.sync.google.mapping_content import content_of, word
from app.modules.calendars.sync.google.mapping_times import (
    Unreadable,
    When,
    length,
    recurring,
    when,
)
from app.modules.calendars.sync.provider import RemoteItem

type Json = Mapping[str, Any]

UID_KEY = "herdUid"
COPY_KEY = "herdCopy"  # a mirror copy's account mark (`remote_ids.owner_mark`, M10b-B-1)


@dataclass(frozen=True, slots=True)
class Group:
    master: Json
    exceptions: tuple[Json, ...] = ()
    cut: bool = False  # exceptions beyond what the read takes (`groups.GROUP_PAGES`)


def group_etag(group: Group) -> str:
    parts = [[str(p.get("id")), str(p.get("etag")), str(p.get("status"))] for p in group.exceptions]
    head = [
        str(group.master.get("id")),
        str(group.master.get("etag")),
        str(group.master.get("status")),
    ]
    data = json.dumps([head, *sorted(parts)])
    return f'"{hashlib.sha256(data.encode()).hexdigest()[:40]}"'


def cancelled(event: Json) -> bool:
    return event.get("status") == "cancelled"


def _alarms(event: Json) -> tuple[int, ...]:
    reminders = event.get("reminders")
    if not isinstance(reminders, Mapping) or reminders.get("useDefault") is not False:
        return ()
    listed = reminders.get("overrides")
    minutes = {
        o["minutes"]
        for o in (listed if isinstance(listed, list) else [])
        if isinstance(o, Mapping)
        and isinstance(o.get("minutes"), int)
        and 0 <= o["minutes"] <= MAX_ALARM_MINUTES
    }
    return tuple(sorted(minutes))[:MAX_ALARMS]


def _private(master: Json) -> Json:
    extended = master.get("extendedProperties")
    private = extended.get("private") if isinstance(extended, Mapping) else None
    return private if isinstance(private, Mapping) else {}


def _uid(master: Json) -> str:
    ours = _private(master).get(UID_KEY)
    return (
        word(ours, MAX_UID)
        or word(master.get("iCalUID"), MAX_UID)
        or f"{master.get('id')}@google.com"[:MAX_UID]
    )


def _organiser(master: Json) -> tuple[str | None, bool]:
    organizer = master.get("organizer")
    if not isinstance(organizer, Mapping):
        return None, True
    if organizer.get("self") is True:
        return None, True
    return word(organizer.get("email"), EMAIL_MAX), False


def _series(master: Json, zone: str) -> tuple[Series, When]:
    start = when(master.get("start"), zone)
    duration = length(start, master.get("end"), zone)
    lines_ = master.get("recurrence")
    if isinstance(lines_, list) and lines_:
        found = recurring(start, duration, [str(line) for line in lines_])
        if found is None:
            raise Unreadable()
        return found, start
    return Series(start.wall, duration, start.zone, start.all_day), start


def original_wall(exception: Json, series: Series) -> datetime:
    """An exception's occurrence as the series' wall time."""
    original = when(exception.get("originalStartTime"), series.tzid or "UTC")
    if series.all_day or original.all_day:
        return datetime.combine(original.wall.date(), datetime.min.time())
    assert series.tzid is not None
    return zones.wall(original.instant, series.tzid)


def same(a: Content, b: Content) -> bool:
    """Equal but for the attendees' order and the sequence."""

    def key(c: Content) -> Content:
        people = tuple(sorted(c.attendees, key=lambda a: (a.email.casefold(), a.email)))
        return replace(c, attendees=people, sequence=0)

    return key(a) == key(b)


def held_as(
    exception: Json, series: Series, zone: str, master: Content, identity: str | None
) -> tuple[datetime, OverrideDraft | None, bool]:
    """A live exception as its occurrence (the series' wall time), its override (None
    when it says what its occurrence says) and whether its read was lossy;
    `Unreadable`/`SeriesInvalid` when it cannot be read."""
    named = original_wall(exception, series)
    start = when(exception.get("start"), series.tzid or zone)
    own = Series(start.wall, length(start, exception.get("end"), zone), start.zone, start.all_day)
    read = content_of(exception, identity)
    plain = own == Series(named, series.duration, series.tzid, series.all_day)
    if plain and same(read.content, master):
        return named, None, read.lossy
    return named, OverrideDraft(named, own, read.content), read.lossy


def _overrides(
    series: Series, group: Group, zone: str, master: Content, identity: str | None
) -> tuple[Series, tuple[OverrideDraft, ...], bool]:
    exdates = set(series.exdates)
    overrides: dict[datetime, OverrideDraft] = {}
    lossy = group.cut
    for exception in group.exceptions:
        try:
            if cancelled(exception):
                exdates.add(original_wall(exception, series))
                continue
            named, override, cut = held_as(exception, series, zone, master, identity)
        except (Unreadable, SeriesInvalid):
            lossy = True
            continue
        lossy = lossy or cut
        if override is None:
            continue
        if len(overrides) < MAX_OVERRIDES:
            overrides[named] = override
        else:
            lossy = True
    shaped = replace(series, exdates=tuple(sorted(exdates - set(overrides))))
    return shaped, tuple(overrides[k] for k in sorted(overrides)), lossy


def to_local(group: Group, *, zone: str, identity: str | None = None) -> RemoteItem:
    """The group as one remote object; `zone`: the calendar's (for times without one),
    `identity`: the account's own address (her answer, review R14-4)."""
    master = group.master
    remote_id = str(master.get("id"))
    if cancelled(master):
        return RemoteItem(remote_id, None, deleted=True)
    etag = group_etag(group)
    organiser, mine = _organiser(master)
    read = content_of(master, identity)
    try:
        series, start = _series(master, zone)
        series, overrides, cut = _overrides(series, group, zone, read.content, identity)
    except (Unreadable, SeriesInvalid):
        return RemoteItem(remote_id, etag, organiser_is_self=mine)
    single = series.rrule is None and not series.rdates
    draft = EventDraft(
        uid=_uid(master),
        series=series,
        content=read.content,
        organiser=organiser,
        overrides=overrides if not single else (),
        alarms=_alarms(master),
        utc_start=start.instant if single and not start.zoned and not start.all_day else None,
    )
    lossy = read.lossy or (cut and not single)
    mark = _private(master).get(COPY_KEY)
    copy_mark = mark if isinstance(mark, str) else None
    return RemoteItem(
        remote_id, etag, draft, organiser_is_self=mine, lossy=lossy, copy_mark=copy_mark
    )


def lossy(group: Group, zone: str, identity: str | None) -> bool:
    """Whether Google holds more of the group than a read takes (`RemoteItem.lossy`)."""
    return to_local(group, zone=zone, identity=identity).lossy
