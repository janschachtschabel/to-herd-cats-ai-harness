"""The calendar scenario of the load test (plan M10 Task 23), used by loadmix.py with
`--scenario calendar`: the mix by person and one action of each kind (see loadmix.py's
docstring). `timed(name, request)` is loadmix's: it awaits the request and records it.
"""

import random
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

HEADERS = {"X-Requested-With": "herd"}
WORDS = "angebot bericht budget handbuch kunde planung projekt server termin urlaub".split()
CALENDAR_PATTERN = (
    ["calendar_week"] * 8
    + ["calendar_mine"] * 3
    + ["freebusy"] * 3
    + ["event_write"] * 3
    + ["message_write"] * 3
)  # 20 slots of 5 %; message_write is loadmix's own
CALENDAR_ACTIVITIES = frozenset(CALENDAR_PATTERN) - {"message_write"}
ZONE = ZoneInfo("Europe/Berlin")
# Free/busy counts 60 queries per asker in 10 minutes: at THINK 2 a person takes a turn
# about every 2 s (300 in 10 minutes), so she asks on every fifth (60) and takes the
# week view on the others; a slower turn stays further below.
FREEBUSY_EVERY = 5

type Timed = Callable[[str, Awaitable[httpx.Response]], Awaitable[httpx.Response | None]]


def this_week() -> tuple[str, str]:
    """This week in Europe/Berlin, Monday to Monday, as the calendar page asks it."""
    today = datetime.now(ZONE).replace(hour=0, minute=0, second=0, microsecond=0)
    monday = today - timedelta(days=today.weekday())
    return monday.isoformat(), (monday + timedelta(days=7)).isoformat()


async def _week(timed: Timed, c: httpx.AsyncClient, name: str, mine: bool) -> None:
    start, end = this_week()
    params: dict[str, Any] = {"from": start, "to": end, "time_zone": "Europe/Berlin", "limit": 100}
    if mine:
        params["mine"] = "true"
    while True:
        response = await timed(name, c.get("/api/calendar/events", params=params))
        cursor = None if response is None or response.status_code != 200 else response.json()
        if not cursor or not cursor.get("next_cursor"):
            return
        params["cursor"] = cursor["next_cursor"]


async def act(
    activity: str,
    team: dict[str, Any],
    c: httpx.AsyncClient,
    rng: random.Random,
    turn: int,
    timed: Timed,
) -> None:
    """One action of a person of the calendar scenario (`activity` one of
    `CALENDAR_ACTIVITIES`)."""
    if activity == "calendar_week" or (activity == "freebusy" and turn % FREEBUSY_EVERY):
        await _week(timed, c, "calendar_week", mine=False)
    elif activity == "calendar_mine":
        await _week(timed, c, "calendar_mine", mine=True)
    elif activity == "freebusy":
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        body = {
            "people": [m["id"] for m in rng.sample(team["people"], 3)],
            "start": start.isoformat(),
            "end": (start + timedelta(days=14)).isoformat(),
        }
        await timed("freebusy", c.post("/api/calendar/freebusy", json=body, headers=HEADERS))
    elif activity == "event_write":
        start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        start += timedelta(days=rng.randint(0, 13), hours=rng.randint(1, 10))
        event = {
            "title": " ".join(rng.choices(WORDS, k=3)),
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(minutes=30)).isoformat(),
        }
        path = f"/api/calendars/{team['calendar_id']}/events"
        await timed("event_write", c.post(path, json=event, headers=HEADERS))
