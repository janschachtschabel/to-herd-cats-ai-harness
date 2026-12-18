"""Calendars in the demo (M10), through the public API only, in the week after the
seed's day (Monday to Friday, Europe/Berlin):

- Anna (moderator) makes the calendar „Team Nord“ in the team space with the weekly
  series „Wochenrunde“ (Mondays 09:30–10:00), inviting Ben, Clara and an outside
  address („Kundin Kerstin“, never sent: the system delivers no mail); Ben accepts,
  Clara answers „vielleicht“;
- „Kick-off Projekt Kranich“ on Wednesday (Raum Elbe; Anna's default reminder, and
  Clara's own a day before) and the day out „Betriebsausflug“ on Friday (all day, free);
- Ben's private „Arzttermin“ on Thursday in the team calendar (everyone else sees only
  „Belegt“) and his „Zahnarzt“ in his own calendar (only his; busy for free/busy).

With `--calendar-stub URL` only (never the outside network by default): syncing is
switched on and Anna connects the CalDAV server at URL (the CalDAV stub of the tests,
`tests/support/caldav_stub_process.py`, with its fixed test access, no secret) and
links its calendar „Arbeit“ both ways. The installation needs the stub's host in
`HERD_CALENDAR_ALLOWED_HOSTS`, its certificate trusted (`SSL_CERT_FILE`) and
`HERD_SECRET_KEY` (the app password is stored `enc:`).
"""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.demo.api import DemoFailed, Locale, call, first


@dataclass(frozen=True)
class CalendarTexts:
    name: str
    weekly: str
    kick_off: str
    room: str
    kick_off_text: str
    day_out: str
    doctor: str  # Ben's private appointment in the team calendar
    dentist: str  # in his own
    outside: str  # the outside guest's name


TEXTS: dict[Locale, CalendarTexts] = {
    "de": CalendarTexts(
        name="Team Nord",
        weekly="Wochenrunde",
        kick_off="Kick-off Projekt Kranich",
        room="Raum Elbe",
        kick_off_text="Ziele, Rollen und die ersten zwei Wochen.",
        day_out="Betriebsausflug",
        doctor="Arzttermin",
        dentist="Zahnarzt",
        outside="Kundin Kerstin",
    ),
    "en": CalendarTexts(
        name="Team North",
        weekly="Weekly meeting",
        kick_off="Kick-off Project Crane",
        room="Room Elbe",
        kick_off_text="Goals, roles and the first two weeks.",
        day_out="Company outing",
        doctor="Doctor's appointment",
        dentist="Dentist",
        outside="Kerstin, customer",
    ),
}
NAME = TEXTS["de"].name
ZONE = "Europe/Berlin"
OUTSIDE_EMAIL = "kerstin@kunde.example"
OUTSIDE = {"type": "email", "email": OUTSIDE_EMAIL, "name": TEXTS["de"].outside}
STUB_USER = "user"  # the CalDAV stub's fixed test access (tests/support/caldav_stub.py)
STUB_PASSWORD = "app-password"  # noqa: S105 -- the stub's, not a secret of anyone
STUB_CALENDAR = "Arbeit"


@dataclass
class SeededCalendar:
    calendar_id: str = ""
    week: str = ""  # the Monday of the demo's week (YYYY-MM-DD)
    series_id: str = ""
    kick_off_id: str = ""
    account_id: str | None = None
    link_id: str | None = None
    name: str = field(default=NAME, compare=False)  # the team calendar's, in its language


def next_monday(today: date) -> date:
    return today + timedelta(days=7 - today.weekday())


def _at(day: date, clock: str) -> str:
    """A wall time in Berlin as an instant with its offset (the API takes instants)."""
    hour, minute = (int(part) for part in clock.split(":"))
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ZoneInfo(ZONE)).isoformat()


async def _event(
    client: httpx.AsyncClient, calendar_id: str, body: dict[str, object]
) -> dict[str, Any]:
    made: dict[str, Any] = await call(client, "POST", f"/api/calendars/{calendar_id}/events", body)
    return made


async def _timed(
    client: httpx.AsyncClient, calendar_id: str, day: date, span: tuple[str, str], **more: object
) -> dict[str, Any]:
    body = {"starts_at": _at(day, span[0]), "ends_at": _at(day, span[1]), "time_zone": ZONE}
    return await _event(client, calendar_id, body | more)


async def _personal_calendar(client: httpx.AsyncClient) -> str:
    spaces = await call(client, "GET", "/api/spaces?limit=100&include_others_personal=false")
    personal = first(spaces["items"], lambda s: s["kind"] == "personal", "personal_space")["id"]
    calendars = await call(client, "GET", "/api/calendars?limit=100")
    found = first(
        calendars["items"],
        lambda c: c["space_id"] == personal and c["is_default"],
        "personal_calendar",
    )
    return str(found["id"])


async def _series(
    people: dict[str, httpx.AsyncClient],
    calendar_id: str,
    monday: date,
    ids: dict[str, str],
    texts: CalendarTexts,
) -> str:
    anna, ben, clara = people["anna"], people["ben"], people["clara"]
    series = await _timed(
        anna, calendar_id, monday, ("09:30", "10:00"), title=texts.weekly, rrule="FREQ=WEEKLY"
    )
    outside = {"type": "email", "email": OUTSIDE_EMAIL, "name": texts.outside}
    invited = [{"type": "user", "id": ids["ben"]}, {"type": "user", "id": ids["clara"]}, outside]
    path = f"/api/events/{series['id']}"
    set_out = await call(
        anna, "PUT", f"{path}/attendees", {"version": series["version"], "attendees": invited}
    )
    version = set_out["version"]
    await call(ben, "POST", f"{path}/response", {"response": "accepted", "version": version})
    await call(clara, "POST", f"{path}/response", {"response": "tentative", "version": version})
    return str(series["id"])


async def _connect_stub(
    admin: httpx.AsyncClient, anna: httpx.AsyncClient, url: str, seeded: SeededCalendar
) -> None:
    settings = await call(admin, "GET", "/api/admin/calendar-settings")
    switch = {"sync_enabled": True, "version": settings["version"]}
    await call(admin, "PUT", "/api/admin/calendar-settings", switch)
    found = await call(anna, "POST", "/api/calendar/accounts/caldav/discovery", {"url": url})
    account = await call(
        anna,
        "POST",
        "/api/calendar/accounts",
        {
            "provider": "caldav",
            "origins": [found["origin"]],
            "username": STUB_USER,
            "password": STUB_PASSWORD,
        },
    )
    seeded.account_id = str(account["id"])
    remote = await call(anna, "GET", f"/api/calendar/accounts/{account['id']}/remote-calendars")
    work = next((c for c in remote["items"] if c["name"] == STUB_CALENDAR), None)
    if work is None:
        raise DemoFailed(f"the CalDAV stub has no calendar {STUB_CALENDAR}")
    link = await call(
        anna,
        "POST",
        f"/api/calendar/accounts/{account['id']}/links",
        {"remote_id": work["remote_id"], "mode": "two_way"},
    )
    seeded.link_id = str(link["id"])


def summary(seeded: SeededCalendar, calendar_stub: str | None) -> str:
    """What the seed's last line says of the calendars."""
    said = f", calendar {seeded.name} (week of {seeded.week})"
    if seeded.account_id:
        said += f", Anna's CalDAV account on {calendar_stub} ({STUB_CALENDAR} linked)"
    return said


async def build(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    *,
    space_id: str,
    ids: dict[str, str],
    calendar_stub: str | None,
    today: date | None = None,
    locale: Locale = "de",
) -> SeededCalendar:
    texts = TEXTS[locale]
    monday = next_monday(today or datetime.now(UTC).date())
    anna, ben, clara = people["anna"], people["ben"], people["clara"]
    calendar = await call(
        anna,
        "POST",
        f"/api/spaces/{space_id}/calendars",
        {"name": texts.name, "color": "teal", "time_zone": ZONE},
    )
    seeded = SeededCalendar(
        calendar_id=str(calendar["id"]), week=monday.isoformat(), name=texts.name
    )
    seeded.series_id = await _series(people, seeded.calendar_id, monday, ids, texts)
    wednesday, thursday, friday = (monday + timedelta(days=n) for n in (2, 3, 4))
    kick_off = await _timed(
        anna,
        seeded.calendar_id,
        wednesday,
        ("14:00", "15:30"),
        title=texts.kick_off,
        location=texts.room,
        description=texts.kick_off_text,
    )
    seeded.kick_off_id = str(kick_off["id"])
    reminders = {"minutes": [24 * 60], "version": kick_off["version"]}
    await call(clara, "PUT", f"/api/events/{seeded.kick_off_id}/reminders", reminders)
    day_out = {"all_day": True, "first_day": friday.isoformat(), "last_day": friday.isoformat()}
    await _event(anna, seeded.calendar_id, {"title": texts.day_out} | day_out)
    await _timed(
        ben,
        seeded.calendar_id,
        thursday,
        ("08:00", "09:00"),
        title=texts.doctor,
        visibility="private",
    )
    own = await _personal_calendar(ben)
    await _timed(ben, own, thursday, ("16:00", "17:00"), title=texts.dentist)
    if calendar_stub is not None:
        await _connect_stub(admin, anna, calendar_stub, seeded)
    return seeded
