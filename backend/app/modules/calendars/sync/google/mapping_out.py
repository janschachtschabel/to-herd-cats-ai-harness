"""What goes to Google for a draft (plan M10 task 14, decisions 14 and 15): pure.

- `to_remote`: the series' (or single event's) body: times with their zone (all-day as
  dates), the rule, RDATEs and EXDATEs as `recurrence` lines, title, place, text,
  status, `visibility` (`private` or `default`), `transparency`, the attendees, our
  UID (`extendedProperties.private.herdUid`) and the alarms when the draft carries
  some (else Google's reminders stay). A cancelled event is sent `cancelled`: Google
  knows no cancelled event that still shows, so it is deleted there.
- `exceptions_out`: each override as its occurrence's instance (`ids.instance_id`,
  its original start in UTC; the original start as Google names it), with the
  override's own times and content.
- `attendees_out`: the attendees are the draft's addresses only (the system's people
  and agents are never given to a provider, decision 15). An address Google already
  lists keeps Google's entry (its answer, its name); the person's own entry (`self`)
  takes her answer (`Content.own`); a resource stays; any other entry Google lists is
  gone. New addresses go as `needsAction`.
- `reverted`: an exception Google holds that the draft no longer overrides, written
  back to its plain occurrence (its original times, the series' content).
- `response_out`: for an event organised elsewhere only her answer goes, as her own
  entry's `responseStatus` (None when nothing is to change).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.modules.calendars.attendee_models import fold_address
from app.modules.calendars.ical.drafts import Content, EventDraft, OverrideDraft, Response, Role
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_series import instant
from app.modules.calendars.sync.google import ids
from app.modules.calendars.sync.google.mapping import RESPONSES, UID_KEY, original_wall
from app.modules.calendars.sync.google.mapping_times import (
    Unreadable,
    end_obj,
    recurrence_lines,
    time_obj,
)

type Json = Mapping[str, Any]

STATUS = {"confirmed": "confirmed", "tentative": "tentative", "cancelled": "cancelled"}
ANSWERS: Mapping[Response, str] = {v: k for k, v in RESPONSES.items()}


@dataclass(frozen=True, slots=True)
class Instance:
    id: str
    original: dict[str, Any]
    body: dict[str, Any]


def _listed(event: Json | None) -> list[Json]:
    found = event.get("attendees") if event is not None else None
    return [a for a in found if isinstance(a, Mapping)] if isinstance(found, list) else []


def attendees_out(content: Content, remote: Sequence[Json]) -> list[dict[str, Any]]:
    wanted = {fold_address(a.email): a for a in content.attendees}
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in remote:
        if entry.get("self") is True:
            mine = dict(entry)
            if content.own is not None and entry.get("organizer") is not True:
                mine["responseStatus"] = ANSWERS[content.own]
            out.append(mine)
            continue
        if entry.get("resource") is True:
            out.append(dict(entry))
            continue
        key = fold_address(str(entry.get("email", "")))
        if key in wanted and key not in seen:
            seen.add(key)
            out.append(dict(entry))
    for key, attendee in wanted.items():
        if key in seen:
            continue
        made: dict[str, Any] = {"email": attendee.email}
        if attendee.name:
            made["displayName"] = attendee.name
        if attendee.role is Role.OPTIONAL:
            made["optional"] = True
        made["responseStatus"] = "needsAction"
        out.append(made)
    return out


def _said(content: Content, remote: Json | None) -> dict[str, Any]:
    return {
        "summary": content.title,
        "location": content.location,
        "description": content.description,
        "status": STATUS[content.status.value],
        "visibility": "private" if content.visibility.value == "private" else "default",
        "transparency": "opaque" if content.busy else "transparent",
        "attendees": attendees_out(content, _listed(remote)),
    }


def to_remote(draft: EventDraft, remote_attendees: Sequence[Json]) -> dict[str, Any]:
    series = draft.series
    body = _said(draft.content, {"attendees": list(remote_attendees)})
    body["start"] = time_obj(series, series.start)
    body["end"] = end_obj(series)
    recurrence = recurrence_lines(series)
    if recurrence:
        body["recurrence"] = recurrence
    body["extendedProperties"] = {"private": {UID_KEY: draft.uid}}
    if draft.alarms:
        overrides = [{"method": "popup", "minutes": m} for m in draft.alarms]
        body["reminders"] = {"useDefault": False, "overrides": overrides}
    return body


def original_of(series: Series, recurrence_id: datetime) -> dict[str, Any]:
    """An occurrence's original start as Google names it."""
    if series.all_day:
        return {"date": recurrence_id.date().isoformat()}
    return time_obj(series, recurrence_id)


def instance_of(master_id: str, series: Series, recurrence_id: datetime) -> str:
    if series.all_day:
        return ids.instance_id(master_id, recurrence_id.date())
    return ids.instance_id(master_id, instant(series, recurrence_id))


def _instance_body(override: OverrideDraft, remote: Json | None) -> dict[str, Any]:
    body = _said(override.content, remote)
    body["start"] = time_obj(override.series, override.series.start)
    body["end"] = end_obj(override.series)
    return body


def exceptions_out(draft: EventDraft, master_id: str, remote: Mapping[str, Json]) -> list[Instance]:
    """Each override as its instance; `remote`: Google's exceptions by id."""
    out = []
    for override in draft.overrides:
        made = instance_of(master_id, draft.series, override.recurrence_id)
        original = original_of(draft.series, override.recurrence_id)
        out.append(Instance(made, original, _instance_body(override, remote.get(made))))
    return out


def reverted(draft: EventDraft, exception: Json) -> dict[str, Any] | None:
    """An exception Google holds that the draft no longer has, as its plain occurrence
    of the series again (its original times, the series' content); None when it
    names no occurrence we can read."""
    try:
        named = original_wall(exception, draft.series)
    except Unreadable:
        return None
    body = _said(draft.content, exception)
    body["status"] = "confirmed"
    body["start"] = original_of(draft.series, named)
    end = named + draft.series.duration
    body["end"] = (
        original_of(draft.series, end)
        if not draft.series.all_day
        else {"date": end.date().isoformat()}
    )
    return body


def response_out(event: Json, own: Response | None) -> dict[str, Any] | None:
    """Her answer on her own entry of `event`; None when nothing is to change."""
    if own is None:
        return None
    listed = _listed(event)
    mine = [a for a in listed if a.get("self") is True and a.get("organizer") is not True]
    if not mine or mine[0].get("responseStatus") == ANSWERS[own]:
        return None
    return {
        "attendees": [
            dict(a) | {"responseStatus": ANSWERS[own]} if a is mine[0] else dict(a) for a in listed
        ]
    }
