"""The demo's calendar part (app/demo/calendar.py, M10): the team calendar „Team
Nord“ with a weekly series whose people answered (an outside address not sent), a
kick-off with Clara's own reminder, a day out, Ben's private appointment that Clara
sees only as busy and Ben's dentist in his own calendar; with `--calendar-stub` only,
Anna's CalDAV account on that stub with its calendar „Arbeit“ linked both ways
(never the outside network by default). Through the public API only."""

from collections.abc import Awaitable, Callable
from datetime import date, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import SecretStr

from app.core.config import get_settings
from app.demo import calendar as demo_calendar
from app.demo.build import seed
from app.modules.calendars.sync import providers
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.users.models import User
from scripts.demo_seed import main
from tests.factories import PASSWORD
from tests.support.caldav_stub import CalDavStub
from tests.test_demo_seed import DEMO_PASSWORD, _handle, demo  # noqa: F401 -- the fixture


async def _get(client: AsyncClient, path: str, **params: Any) -> Any:
    response = await client.get(path, params=params)
    assert response.status_code == 200, response.text
    return response.json()


async def _week(client: AsyncClient, seeded: Any) -> list[dict[str, Any]]:
    first = date.fromisoformat(seeded.calendar.week)
    window = {
        "from": f"{first.isoformat()}T00:00:00Z",
        "to": f"{(first + timedelta(days=7)).isoformat()}T00:00:00Z",
        "limit": 100,
    }
    return list((await _get(client, "/api/calendar/events", **window))["items"])


async def test_the_team_calendar_holds_a_series_a_kick_off_a_day_out_and_a_private_hour(
    demo: dict[str, Any],  # noqa: F811
) -> None:
    seeded, clara = demo["seeded"], demo["clients"]["clara"]
    calendars = await _get(clara, f"/api/spaces/{seeded.space_id}/calendars", limit=100)
    assert [c["name"] for c in calendars["items"] if not c["is_default"]] == ["Team Nord"]
    week = await _week(clara, seeded)
    titles = sorted(o["title"] or "(belegt)" for o in week)
    assert titles == ["(belegt)", "Betriebsausflug", "Kick-off Projekt Kranich", "Wochenrunde"]
    hidden = next(o for o in week if o["redacted"])
    assert hidden["location"] is None and hidden["visibility"] == "private"
    series = next(o for o in week if o["title"] == "Wochenrunde")
    assert series["recurring"] and series["event_id"] == seeded.calendar.series_id
    out = next(o for o in week if o["title"] == "Betriebsausflug")
    assert out["all_day"] and not out["busy"]


async def test_the_series_people_answered_and_the_outside_address_was_not_sent(
    demo: dict[str, Any],  # noqa: F811
) -> None:
    seeded, anna = demo["seeded"], demo["clients"]["anna"]
    event = await _get(anna, f"/api/events/{seeded.calendar.series_id}")
    assert event["rrule"] == "FREQ=WEEKLY" and event["time_zone"] == "Europe/Berlin"
    people = await _get(anna, f"/api/events/{seeded.calendar.series_id}/attendees", limit=100)
    answers = {(a["name"], a["response"], a["delivery"]) for a in people["items"]}
    assert answers == {
        ("Ben Berg", "accepted", "internal"),
        ("Clara Klein", "tentative", "internal"),
        ("Kundin Kerstin", "needs_action", "not_sent"),
    }


async def test_clara_keeps_her_own_reminder_and_ben_his_dentist(
    demo: dict[str, Any],  # noqa: F811
) -> None:
    seeded, clients = demo["seeded"], demo["clients"]
    kick_off = seeded.calendar.kick_off_id
    assert (await _get(clients["clara"], f"/api/events/{kick_off}/reminders"))["minutes"] == [1440]
    assert (await _get(clients["anna"], f"/api/events/{kick_off}/reminders"))["minutes"] == [10]
    mine = await _week(clients["ben"], seeded)
    assert "Zahnarzt" in {o["title"] for o in mine}
    assert "Zahnarzt" not in {o["title"] for o in await _week(clients["anna"], seeded)}
    assert seeded.calendar.account_id is None  # no stub, no connection


async def test_with_a_stub_anna_has_one_caldav_account_with_its_calendar_linked(
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
    session: Any,
    caldav_egress: CalDavStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(providers.PROVIDERS, "caldav", CalDavProvider())
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))  # the app password

    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner_user.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        calendar_stub=caldav_egress.state.url("/"),
    )
    anna = await connect()
    await anna.post(
        "/api/auth/login", json={"email": seeded.emails["anna"], "password": DEMO_PASSWORD}
    )
    accounts = (await _get(anna, "/api/calendar/accounts", limit=100))["items"]
    assert [(a["id"], a["provider"], a["origins"]) for a in accounts] == [
        (seeded.calendar.account_id, "caldav", [caldav_egress.state.origin])
    ]
    links = await _get(anna, f"/api/calendar/accounts/{seeded.calendar.account_id}/links")
    assert [(link["mode"], link["id"]) for link in links["items"]] == [
        ("two_way", seeded.calendar.link_id)
    ]
    assert demo_calendar.STUB_PASSWORD not in repr(seeded)


def test_the_seed_takes_a_calendar_stub_address_by_argument(monkeypatch: Any) -> None:
    seen: list[Any] = []

    async def fake_main(*args: Any) -> int:
        seen.append(args)
        return 0

    monkeypatch.setattr("scripts.demo_seed._main", fake_main)
    assert main(["--admin", "a@example.com", "--calendar-stub", "https://localhost:8109"]) == 0
    assert "https://localhost:8109" in seen[-1]
    assert main(["--admin", "a@example.com"]) == 0
    assert "https://localhost:8109" not in seen[-1]
