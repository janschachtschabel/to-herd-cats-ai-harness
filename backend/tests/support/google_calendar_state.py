"""What the Google Calendar stub holds and how it answers (plan M10 task 14), apart from
its HTTP serving (`google_calendar_stub.py`).

- Calendars (`calendar(...)`) hold events as Google's JSON by id. Every change raises
  the calendar's counter; a sync token is `s<counter>`, a page token `p<offset>:<counter
  at the first page>`; `expire(calendar)` makes every token so far answer 410.
- A full list gives live events and cancelled exceptions (`singleEvents` false); one
  from a token every event changed since, deleted ones (`cancelled`) too; `iCalUID`
  gives the series and its exceptions.
- Insert takes our own id (base32hex, 5 to 1,024 characters): an id held already,
  deleted ones too, is 409 (Google never takes a deleted id again). An instance id
  (`<series>_<UTC start>`, an all-day one `<series>_<date>`) of a live series becomes
  an exception on its first patch. Patch and delete check `If-Match` (412). An event
  whose organiser is someone else takes only its attendees and what an attendee may
  set on her copy, `transparency` and `reminders` (403 `forbiddenForNonOrganizer` for
  anything else).
- `subject`: the account (`calendarList/primary` names it). `tokens`: the bearer
  tokens it takes (None: any), `refused` those it answers 401 (an expired one). `fail(...)` scripts the
  next answers (403 with a reason, 429 with `Retry-After`, any status). `log` records
  every request (method, path, query, headers, body), `sendUpdates` included.
"""

import itertools
import re
import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

ID = re.compile(r"[0-9a-v]{5,1024}")
INSTANCE = re.compile(r"(?P<master>[0-9a-v]{5,1024})_(?P<stamp>\d{8}(T\d{6}Z)?)")
OWNER = "anna@example.com"
ATTENDEE_FIELDS = {"attendees", "transparency", "reminders"}

type Json = dict[str, Any]


@dataclass
class Logged:
    method: str
    path: str
    query: dict[str, str]
    headers: dict[str, str]
    body: Json | None


@dataclass
class Scripted:
    status: int
    reason: str | None = None
    retry_after: str | None = None
    method: str | None = None  # only for requests of this method


@dataclass
class StubCalendar:
    summary: str
    access_role: str = "owner"
    time_zone: str = "Europe/Berlin"
    events: dict[str, Json] = field(default_factory=dict)
    changed: dict[str, int] = field(default_factory=dict)
    counter: int = 0
    expired_below: int = 0


@dataclass
class Answer:
    status: int
    body: Json | None = None
    headers: dict[str, str] = field(default_factory=dict)


def error(status: int, reason: str = "error") -> Answer:
    return Answer(status, {"error": {"code": status, "errors": [{"reason": reason}]}})


@dataclass
class GoogleStubState:
    calendars: dict[str, StubCalendar] = field(default_factory=dict)
    tokens: set[str] | None = None
    subject: str = OWNER  # the account: its primary calendar's id
    refused: set[str] = field(default_factory=set)  # bearer tokens answered 401
    page_size: int = 250
    failures: deque[Scripted] = field(default_factory=deque)
    log: list[Logged] = field(default_factory=list)
    lock: threading.RLock = field(default_factory=threading.RLock)
    _etags: Any = field(default_factory=lambda: itertools.count(1))

    def reset(self) -> None:
        fresh = GoogleStubState()
        for name in fresh.__dataclass_fields__:
            if name != "lock":
                setattr(self, name, getattr(fresh, name))

    # -- the remote side, for tests -------------------------------------------------

    def calendar(self, cal_id: str, summary: str = "Google", **fields: Any) -> StubCalendar:
        made = StubCalendar(summary, **fields)
        self.calendars[cal_id] = made
        return made

    def touch(self, cal_id: str, event_id: str) -> None:
        cal = self.calendars[cal_id]
        cal.counter += 1
        cal.changed[event_id] = cal.counter
        cal.events[event_id]["etag"] = f'"{next(self._etags)}"'

    def add(self, cal_id: str, data: Json) -> str:
        with self.lock:
            event = {"status": "confirmed", "organizer": {"email": OWNER, "self": True}} | data
            event.setdefault("iCalUID", f"{event['id']}@google.com")
            self.calendars[cal_id].events[event["id"]] = event
            self.touch(cal_id, event["id"])
            return str(event["id"])

    def edit(self, cal_id: str, event_id: str, **fields: Any) -> None:
        with self.lock:
            self.calendars[cal_id].events[event_id].update(fields)
            self.touch(cal_id, event_id)

    def remove(self, cal_id: str, event_id: str) -> None:
        self.edit(cal_id, event_id, status="cancelled")

    def expire(self, cal_id: str) -> None:
        cal = self.calendars[cal_id]
        cal.expired_below = cal.counter + 1

    def fail(self, status: int, reason: str | None = None, **more: Any) -> None:
        self.failures.append(Scripted(status, reason, **more))

    def requests(self, method: str | None = None) -> list[Logged]:
        return [r for r in self.log if method is None or r.method == method]

    # -- answering --------------------------------------------------------------------

    def scripted(self, method: str) -> Answer | None:
        for n, failure in enumerate(self.failures):
            if failure.method in (None, method):
                del self.failures[n]
                answer = error(failure.status, failure.reason or "error")
                if failure.retry_after is not None:
                    answer.headers["Retry-After"] = failure.retry_after
                return answer
        return None

    def calendar_list(self, query: dict[str, str]) -> Answer:
        items = [
            {"id": k, "summary": c.summary, "accessRole": c.access_role, "timeZone": c.time_zone}
            for k, c in sorted(self.calendars.items())
        ]
        start = int(query.get("pageToken", "0"))
        size = int(query.get("maxResults", "100"))
        body: Json = {"items": items[start : start + size]}
        if start + size < len(items):
            body["nextPageToken"] = str(start + size)
        return Answer(200, body)

    def primary(self) -> Answer:
        return Answer(200, {"id": self.subject, "primary": True, "accessRole": "owner"})

    def events(self, cal_id: str, query: dict[str, str]) -> Answer:
        cal = self.calendars.get(cal_id)
        if cal is None:
            return error(404, "notFound")
        if "iCalUID" in query:
            found = [e for e in cal.events.values() if e.get("iCalUID") == query["iCalUID"]]
            ordered = sorted(found, key=lambda e: e["id"])
            start, size = int(query.get("pageToken", "0")), int(query.get("maxResults", "250"))
            body: Json = {"items": ordered[start : start + size]}
            if start + size < len(ordered):
                body["nextPageToken"] = str(start + size)
            return Answer(200, body)
        offset, upto = 0, cal.counter
        if "pageToken" in query:
            first, _, at = query["pageToken"][1:].partition(":")
            offset, upto = int(first), int(at)
        token = query.get("syncToken")
        if token is not None:
            since = int(token[1:])
            if since < cal.expired_below:
                return error(410, "fullSyncRequired")
            chosen = [k for k, n in cal.changed.items() if since < n <= upto]
        else:
            chosen = [
                k
                for k, e in cal.events.items()
                if e.get("status") != "cancelled" or "recurringEventId" in e
            ]
        keys = sorted(chosen)
        size = int(query.get("maxResults", str(self.page_size)))
        page = keys[offset : offset + size]
        body = {"items": [cal.events[k] for k in page]}
        if offset + size < len(keys):
            body["nextPageToken"] = f"p{offset + size}:{upto}"
        else:
            body["nextSyncToken"] = f"s{upto}"
        return Answer(200, body)

    def get(self, cal_id: str, event_id: str) -> Answer:
        event = self.calendars[cal_id].events.get(event_id)
        return Answer(200, event) if event is not None else error(404, "notFound")

    def insert(self, cal_id: str, body: Json) -> Answer:
        cal = self.calendars[cal_id]
        made = str(body.get("id", ""))
        if not ID.fullmatch(made):
            return error(400, "invalid")
        if made in cal.events:
            return error(409, "duplicate")
        self.add(cal_id, body | {"id": made, "status": body.get("status", "confirmed")})
        return Answer(200, cal.events[made])

    def _instance(self, cal: StubCalendar, event_id: str) -> Json | None:
        match = INSTANCE.fullmatch(event_id)
        master = cal.events.get(match["master"]) if match else None
        if match is None or master is None or not master.get("recurrence"):
            return None
        if master.get("status") == "cancelled":
            return None
        stamp = match["stamp"]
        if "T" in stamp:
            at = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").strftime("%Y-%m-%dT%H:%M:%SZ")
            original: Json = {"dateTime": at, "timeZone": master["start"].get("timeZone")}
        else:
            original = {"date": datetime.strptime(stamp, "%Y%m%d").date().isoformat()}
        return {
            "id": event_id,
            "recurringEventId": master["id"],
            "originalStartTime": original,
            "iCalUID": master.get("iCalUID"),
            "organizer": master.get("organizer"),
            "status": "confirmed",
        }

    def patch(self, cal_id: str, event_id: str, body: Json, if_match: str | None) -> Answer:
        cal = self.calendars[cal_id]
        event = cal.events.get(event_id)
        if event is None:
            event = self._instance(cal, event_id)
            if event is None:
                return error(404, "notFound")
            cal.events[event_id] = event
        elif if_match is not None and if_match != event.get("etag"):
            return error(412, "conditionNotMet")
        organizer = event.get("organizer") or {}
        if organizer.get("self") is False and set(body) - ATTENDEE_FIELDS:
            return error(403, "forbiddenForNonOrganizer")
        for key, value in body.items():  # Google merges nested objects; null clears
            if value is None:
                event.pop(key, None)
            elif isinstance(value, dict):
                held = event.get(key) if isinstance(event.get(key), dict) else {}
                merged = held | value
                event[key] = {k: v for k, v in merged.items() if v is not None}
            else:
                event[key] = value
        self.touch(cal_id, event_id)
        return Answer(200, event)

    def delete(self, cal_id: str, event_id: str, if_match: str | None) -> Answer:
        event = self.calendars[cal_id].events.get(event_id)
        if event is None:
            return error(404, "notFound")
        if event.get("status") == "cancelled":
            return error(410, "deleted")
        if if_match is not None and if_match != event.get("etag"):
            return error(412, "conditionNotMet")
        self.remove(cal_id, event_id)
        return Answer(204)
