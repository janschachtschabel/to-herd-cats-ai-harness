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
  written back, `mapping_out.reverted`) is none. The UID is
  ours where we sent it (`extendedProperties.private.herdUid`: Google keeps its own
  `iCalUID` for an event made with an id), else Google's `iCalUID`. Texts lose control
  characters and are cut to decision 5's lengths. Visibility `private` and
  `confidential` are private; `transparent` is free. Attendees are addresses: a
  resource is left out, and the person's own entry (`self`, not the organiser) is her
  answer (`Content.own`), never an address. `organizer.self` says whether she
  organises it (I12). Alarms only when the event names its own (`useDefault` false).
  What cannot be read (no start, a rule the reader does not take) is an item without
  a draft: the engine skips it and never takes it as gone.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from app.modules.calendars import zones
from app.modules.calendars.attendee_models import EMAIL_MAX
from app.modules.calendars.ical import lines
from app.modules.calendars.ical.drafts import (
    MAX_ALARM_MINUTES,
    MAX_ALARMS,
    MAX_ATTENDEES,
    MAX_DESCRIPTION,
    MAX_LOCATION,
    MAX_OVERRIDES,
    MAX_TITLE,
    MAX_UID,
    AttendeeDraft,
    Content,
    EventDraft,
    OverrideDraft,
    Response,
    Role,
    Status,
    Visibility,
)
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_rule import SeriesInvalid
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
MAX_SEQUENCE = 2**31 - 1
RESPONSES: Mapping[str, Response] = {
    "needsAction": Response.NEEDS_ACTION,
    "accepted": Response.ACCEPTED,
    "tentative": Response.TENTATIVE,
    "declined": Response.DECLINED,
}


@dataclass(frozen=True, slots=True)
class Group:
    master: Json
    exceptions: tuple[Json, ...] = ()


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


def _text(value: object, limit: int) -> str:
    return lines.clean(value)[:limit] if isinstance(value, str) else ""


def _word(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    word = lines.one_word(value)
    return word if 0 < len(word) <= limit else None


def _attendees(event: Json) -> tuple[tuple[AttendeeDraft, ...], Response | None]:
    found: list[AttendeeDraft] = []
    own = None
    listed = event.get("attendees")
    for entry in listed if isinstance(listed, list) else []:
        if not isinstance(entry, Mapping) or entry.get("resource") is True:
            continue
        response = RESPONSES.get(str(entry.get("responseStatus")), Response.NEEDS_ACTION)
        if entry.get("self") is True:
            if entry.get("organizer") is not True:
                own = response
            continue
        email = _word(entry.get("email"), EMAIL_MAX)
        if email is None or len(found) >= MAX_ATTENDEES:
            continue
        name = _word(entry.get("displayName"), MAX_TITLE)
        role = Role.OPTIONAL if entry.get("optional") is True else Role.REQUIRED
        found.append(AttendeeDraft(email, name, role, response))
    return tuple(found), own


def content_of(event: Json) -> Content:
    attendees, own = _attendees(event)
    status = {"tentative": Status.TENTATIVE, "cancelled": Status.CANCELLED}
    sequence = event.get("sequence")
    return Content(
        title=_text(event.get("summary"), MAX_TITLE),
        location=_text(event.get("location"), MAX_LOCATION),
        description=_text(event.get("description"), MAX_DESCRIPTION),
        status=status.get(str(event.get("status")), Status.CONFIRMED),
        visibility=(
            Visibility.PRIVATE
            if event.get("visibility") in ("private", "confidential")
            else Visibility.DEFAULT
        ),
        busy=event.get("transparency") != "transparent",
        sequence=min(max(sequence, 0), MAX_SEQUENCE) if isinstance(sequence, int) else 0,
        attendees=attendees,
        own=own,
    )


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


def _uid(master: Json) -> str:
    extended = master.get("extendedProperties")
    private = extended.get("private") if isinstance(extended, Mapping) else None
    ours = private.get(UID_KEY) if isinstance(private, Mapping) else None
    return (
        _word(ours, MAX_UID)
        or _word(master.get("iCalUID"), MAX_UID)
        or f"{master.get('id')}@google.com"[:MAX_UID]
    )


def _organiser(master: Json) -> tuple[str | None, bool]:
    organizer = master.get("organizer")
    if not isinstance(organizer, Mapping):
        return None, True
    if organizer.get("self") is True:
        return None, True
    return _word(organizer.get("email"), EMAIL_MAX), False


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


def _same(a: Content, b: Content) -> bool:
    """Equal but for the attendees' order and the sequence."""

    def key(c: Content) -> Content:
        people = tuple(sorted(c.attendees, key=lambda a: (a.email.casefold(), a.email)))
        return replace(c, attendees=people, sequence=0)

    return key(a) == key(b)


def _overrides(
    series: Series, exceptions: Sequence[Json], zone: str, master: Content
) -> tuple[Series, tuple[OverrideDraft, ...]]:
    exdates = set(series.exdates)
    overrides: dict[datetime, OverrideDraft] = {}
    for exception in exceptions:
        try:
            named = original_wall(exception, series)
        except Unreadable:
            continue
        if cancelled(exception):
            exdates.add(named)
            continue
        try:
            start = when(exception.get("start"), series.tzid or zone)
            own = Series(
                start.wall, length(start, exception.get("end"), zone), start.zone, start.all_day
            )
        except (Unreadable, SeriesInvalid):
            continue
        content = content_of(exception)
        plain = own == Series(named, series.duration, series.tzid, series.all_day)
        if plain and _same(content, master):
            continue  # an exception that says what its occurrence says is none
        if len(overrides) < MAX_OVERRIDES:
            overrides[named] = OverrideDraft(named, own, content)
    shaped = replace(series, exdates=tuple(sorted(exdates - set(overrides))))
    return shaped, tuple(overrides[k] for k in sorted(overrides))


def to_local(group: Group, *, zone: str) -> RemoteItem:
    """The group as one remote object; `zone`: the calendar's (for times without one)."""
    master = group.master
    remote_id = str(master.get("id"))
    if cancelled(master):
        return RemoteItem(remote_id, None, deleted=True)
    etag = group_etag(group)
    organiser, mine = _organiser(master)
    try:
        series, start = _series(master, zone)
        series, overrides = _overrides(series, group.exceptions, zone, content_of(master))
    except (Unreadable, SeriesInvalid):
        return RemoteItem(remote_id, etag, organiser_is_self=mine)
    single = series.rrule is None and not series.rdates
    draft = EventDraft(
        uid=_uid(master),
        series=series,
        content=content_of(master),
        organiser=organiser,
        overrides=overrides if not single else (),
        alarms=_alarms(master),
        utc_start=start.instant if single and not start.zoned and not start.all_day else None,
    )
    return RemoteItem(remote_id, etag, draft, organiser_is_self=mine)
