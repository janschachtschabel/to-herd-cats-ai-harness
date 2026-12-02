"""`reading.Parsed` as JSON (plan M10 task 7b): what a parse in a child process
(`calendars/ical_child.py`) hands back to the process that started it
(`calendars/ical_bounded.py`). Pure.

`dump` writes every field of the drafts; `load` takes back only what `dump` writes,
type by type, and builds each `Series` again (so its shape is checked once more in
the receiving process). Anything else is `TransportError`: the receiver keeps no part
of an answer it cannot read whole.
"""

import json
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any

from app.modules.calendars.ical.drafts import (
    AttendeeDraft,
    Content,
    EventDraft,
    InstanceDraft,
    OverrideDraft,
    Response,
    Role,
    Status,
    Visibility,
)
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.recurrence import Series, SeriesInvalid


class TransportError(ValueError):
    """An answer that is not what `dump` writes."""


def dump(parsed: Parsed) -> bytes:
    events = [_instance(e) if isinstance(e, InstanceDraft) else _event(e) for e in parsed.events]
    body = {
        "events": events,
        "problems": dict(parsed.problems),
        "left_out": sorted(parsed.left_out),
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()


def load(data: bytes) -> Parsed:
    try:
        body = json.loads(data)
        events = [_draft_of(e) for e in _list(_dict(body)["events"])]
        problems = Counter(
            {_str(code): _int(count) for code, count in _dict(body["problems"]).items()}
        )
        left_out = frozenset(_str(uid) for uid in _list(body["left_out"]))
    except (KeyError, TypeError, ValueError, SeriesInvalid, RecursionError) as exc:
        raise TransportError("unreadable answer") from exc
    return Parsed(events, problems, left_out)


def _wall(value: datetime) -> str:
    return value.isoformat()


def _utc(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def _series(series: Series) -> dict[str, Any]:
    d = series.duration
    return {
        "start": _wall(series.start),
        "duration": [d.days, d.seconds, d.microseconds],
        "tzid": series.tzid,
        "all_day": series.all_day,
        "rrule": series.rrule,
        "rdates": [_wall(w) for w in series.rdates],
        "exdates": [_wall(w) for w in series.exdates],
    }


def _content(content: Content) -> dict[str, Any]:
    return {
        "title": content.title,
        "location": content.location,
        "description": content.description,
        "status": content.status.value,
        "visibility": content.visibility.value,
        "busy": content.busy,
        "sequence": content.sequence,
        "attendees": [[a.email, a.name, a.role.value, a.response.value] for a in content.attendees],
    }


def _event(event: EventDraft) -> dict[str, Any]:
    return {
        "uid": event.uid,
        "series": _series(event.series),
        "content": _content(event.content),
        "organiser": event.organiser,
        "overrides": [
            {
                "recurrence_id": _wall(o.recurrence_id),
                "series": _series(o.series),
                "content": _content(o.content),
                "utc_start": _utc(o.utc_start),
            }
            for o in event.overrides
        ],
        "alarms": list(event.alarms),
        "utc_start": _utc(event.utc_start),
    }


def _instance(event: InstanceDraft) -> dict[str, Any]:
    named = event.named
    if not isinstance(named, datetime):
        form = "date"
    else:
        form = "wall" if named.tzinfo is None else "instant"
    return {
        "instance": {form: named.isoformat()},
        "uid": event.uid,
        "series": _series(event.series),
        "content": _content(event.content),
        "organiser": event.organiser,
        "alarms": list(event.alarms),
        "utc_start": _utc(event.utc_start),
    }


def _dict(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("an object")
    return value


def _list(value: object) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError("a list")
    return value


def _str(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("a string")
    return value


def _str_or_none(value: object) -> str | None:
    return None if value is None else _str(value)


def _int(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("an integer")
    return value


def _bool(value: object) -> bool:
    if not isinstance(value, bool):
        raise TypeError("a boolean")
    return value


def _wall_of(value: object) -> datetime:
    wall = datetime.fromisoformat(_str(value))
    if wall.tzinfo is not None:
        raise ValueError("a wall time")
    return wall


def _series_of(value: object) -> Series:
    d = _dict(value)
    days, seconds, micros = (_int(n) for n in _list(d["duration"]))
    return Series(
        start=_wall_of(d["start"]),
        duration=timedelta(days=days, seconds=seconds, microseconds=micros),
        tzid=_str_or_none(d["tzid"]),
        all_day=_bool(d["all_day"]),
        rrule=_str_or_none(d["rrule"]),
        rdates=tuple(_wall_of(w) for w in _list(d["rdates"])),
        exdates=tuple(_wall_of(w) for w in _list(d["exdates"])),
    )


def _attendee_of(value: object) -> AttendeeDraft:
    email, name, role, response = _list(value)
    return AttendeeDraft(
        _str(email), _str_or_none(name), Role(_str(role)), Response(_str(response))
    )


def _content_of(value: object) -> Content:
    d = _dict(value)
    return Content(
        title=_str(d["title"]),
        location=_str(d["location"]),
        description=_str(d["description"]),
        status=Status(_str(d["status"])),
        visibility=Visibility(_str(d["visibility"])),
        busy=_bool(d["busy"]),
        sequence=_int(d["sequence"]),
        attendees=tuple(_attendee_of(a) for a in _list(d["attendees"])),
    )


def _draft_of(value: object) -> EventDraft | InstanceDraft:
    d = _dict(value)
    return _instance_of(d) if "instance" in d else _event_of(d)


def _named_of(value: object) -> date | datetime:
    [(form, text)] = _dict(value).items()
    if form == "date":
        return date.fromisoformat(_str(text))
    if form == "wall":
        return _wall_of(text)
    if form != "instant":
        raise ValueError("a date, a wall time or an instant")
    return _instant_of(text)


def _instant_of(text: object) -> datetime:
    instant = datetime.fromisoformat(_str(text))
    if instant.utcoffset() != timedelta(0):
        raise ValueError("an instant in UTC")
    return instant


def _utc_of(value: object) -> datetime | None:
    return None if value is None else _instant_of(value)


def _instance_of(d: dict[str, Any]) -> InstanceDraft:
    return InstanceDraft(
        uid=_str(d["uid"]),
        named=_named_of(d["instance"]),
        series=_series_of(d["series"]),
        content=_content_of(d["content"]),
        organiser=_str_or_none(d["organiser"]),
        alarms=tuple(_int(m) for m in _list(d["alarms"])),
        utc_start=_utc_of(d["utc_start"]),
    )


def _event_of(value: object) -> EventDraft:
    d = _dict(value)
    overrides = tuple(
        OverrideDraft(
            recurrence_id=_wall_of(_dict(o)["recurrence_id"]),
            series=_series_of(o["series"]),
            content=_content_of(o["content"]),
            utc_start=_utc_of(o["utc_start"]),
        )
        for o in _list(d["overrides"])
    )
    return EventDraft(
        uid=_str(d["uid"]),
        series=_series_of(d["series"]),
        content=_content_of(d["content"]),
        organiser=_str_or_none(d["organiser"]),
        overrides=overrides,
        alarms=tuple(_int(m) for m in _list(d["alarms"])),
        utc_start=_utc_of(d["utc_start"]),
    )
