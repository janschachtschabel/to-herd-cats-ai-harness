"""The company's appointments: what „Team Nord“ meets for, an appointment with the
customer, a colleague's leave, and the customer service's own calendar of who is on duty."""

from dataclasses import dataclass
from datetime import date, timedelta

import httpx

from app.demo.api import Locale, call
from app.demo.calendar import OUTSIDE_EMAIL, TEXTS, ZONE, event, timed


@dataclass(frozen=True)
class CompanyCalendarTexts:
    planning: str
    retro: str
    walkthrough: str
    walkthrough_text: str
    place: str
    leave: str
    duty: str  # the customer service's calendar
    eva: str
    david: str
    review: str


COMPANY: dict[Locale, CompanyCalendarTexts] = {
    "de": CompanyCalendarTexts(
        planning="Sprintplanung",
        retro="Rückblick",
        walkthrough="Schichtpläne mit dem Kunden durchgehen",
        walkthrough_text="Offene Fragen aus der Stichprobe klären, Vertretungen besprechen.",
        place="Hafenlogistik Möwe, Terminal 2",
        leave="Clara im Urlaub",
        duty="Servicedienst",
        eva="Dienst: Eva",
        david="Dienst: David",
        review="Reederei Albers: Störung nachbesprechen",
    ),
    "en": CompanyCalendarTexts(
        planning="Sprint planning",
        retro="Retrospective",
        walkthrough="Go through the shift plans with the customer",
        walkthrough_text="Settle open questions from the sample, talk about substitutes.",
        place="Möwe Port Logistics, terminal 2",
        leave="Clara on leave",
        duty="Service duty",
        eva="On duty: Eva",
        david="On duty: David",
        review="Albers Shipping: review of the fault",
    ),
}
EVERY_OTHER_WEEK = "FREQ=WEEKLY;INTERVAL=2"


async def build(
    people: dict[str, httpx.AsyncClient],
    *,
    calendar_id: str,
    service_space: str,
    monday: date,
    ids: dict[str, str],
    locale: Locale,
) -> None:
    texts = COMPANY[locale]

    def day(offset: int) -> date:
        return monday + timedelta(days=offset)

    def whole(first: int, last: int) -> dict[str, object]:
        return {
            "all_day": True,
            "first_day": day(first).isoformat(),
            "last_day": day(last).isoformat(),
        }

    anna, ben, david = people["anna"], people["ben"], people["david"]
    more: dict[str, object] = {"rrule": EVERY_OTHER_WEEK}
    await timed(anna, calendar_id, day(1), ("10:00", "11:00"), title=texts.planning, **more)
    await timed(anna, calendar_id, day(11), ("11:00", "11:45"), title=texts.retro, **more)
    await event(anna, calendar_id, {"title": texts.leave} | whole(14, 18))
    walk = await timed(
        ben,
        calendar_id,
        day(8),
        ("13:00", "15:00"),
        title=texts.walkthrough,
        description=texts.walkthrough_text,
        location=texts.place,
    )
    outside = {"type": "email", "email": OUTSIDE_EMAIL, "name": TEXTS[locale].outside}
    await _invite(ben, walk, [{"type": "user", "id": ids["farid"]}, outside], people["farid"])

    duty = await call(
        david,
        "POST",
        f"/api/spaces/{service_space}/calendars",
        {"name": texts.duty, "color": "amber", "time_zone": ZONE},
    )
    duty_id = str(duty["id"])
    await event(david, duty_id, {"title": texts.eva} | whole(-7, -3) | more)
    await event(david, duty_id, {"title": texts.david} | whole(0, 4) | more)
    review = await timed(david, duty_id, day(3), ("11:00", "11:30"), title=texts.review)
    await _invite(david, review, [{"type": "user", "id": ids["eva"]}], people["eva"])


async def _invite(
    client: httpx.AsyncClient,
    made: dict[str, object],
    attendees: list[dict[str, str]],
    accepts: httpx.AsyncClient,
) -> None:
    path = f"/api/events/{made['id']}"
    body = {"version": made["version"], "attendees": attendees}
    version = (await call(client, "PUT", f"{path}/attendees", body))["version"]
    await call(accepts, "POST", f"{path}/response", {"response": "accepted", "version": version})
