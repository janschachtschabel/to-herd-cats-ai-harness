"""Google Calendar at a stub for the browser tests (plan M10 task 22): the launcher's
patch (`tests/support/e2e_google.py`) and the stub as a process with one account per
person (`tests/support/google_calendar_stub_process.py`), served here in memory."""

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from app.core import google_transport
from app.modules.calendars.sync import accounts, providers
from app.modules.calendars.sync.google.provider import GOOGLE_BASE, GoogleProvider
from tests.support import e2e_clock, e2e_google
from tests.support.google_calendar_stub_process import Accounts, Served

STUB = "https://localhost:24110/calendar/v3"


def test_install_points_provider_origin_and_egress_at_the_stub_and_undoes() -> None:
    undo = e2e_google.install(STUB)
    try:
        google = providers.PROVIDERS["google"]
        assert isinstance(google, GoogleProvider) and google.base == STUB
        assert accounts.GOOGLE_ORIGIN == "https://localhost:24110"
        assert google_transport.RULES.private_hosts == frozenset({"localhost"})
        rules = google_transport.RULES
        assert (rules.allow_private, rules.allow_http) == (False, False)
    finally:
        undo()
    google = providers.PROVIDERS["google"]
    assert isinstance(google, GoogleProvider) and google.base == GOOGLE_BASE
    assert accounts.GOOGLE_ORIGIN == "https://www.googleapis.com"
    assert google_transport.RULES.private_hosts == frozenset()


def test_install_refuses_plain_http() -> None:
    with pytest.raises(SystemExit, match="https"):
        e2e_google.install("http://localhost:24110/calendar/v3")


def test_the_launcher_serves_google_from_the_stub_only_when_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(e2e_google, "install", seen.append)
    monkeypatch.setattr("app.launch.main", lambda: None)
    monkeypatch.setenv("HERD_ENVIRONMENT", "development")
    monkeypatch.setenv(e2e_clock.CLOCK_FILE, str(tmp_path / "offset"))
    monkeypatch.setattr(e2e_clock, "install", lambda path: lambda: None)
    monkeypatch.delenv(e2e_google.BASE, raising=False)
    e2e_clock.main()
    assert seen == []
    monkeypatch.setenv(e2e_google.BASE, STUB)
    e2e_clock.main()
    assert seen == [STUB]


@pytest.fixture
async def stub() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=Served(Accounts()))
    async with httpx.AsyncClient(transport=transport, base_url="https://localhost") as http:
        yield http


def _as(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_each_token_is_the_account_expected_when_it_was_first_seen(
    stub: httpx.AsyncClient,
) -> None:
    primary = "/calendar/v3/users/me/calendarList/primary"
    assert (await stub.get(primary, headers=_as("at-1"))).status_code == 401  # nobody expected
    await stub.post("/_stub/expect", json={"subject": "anna@e2e.example", "summary": "Anna"})
    assert (await stub.get(primary, headers=_as("at-2"))).json()["id"] == "anna@e2e.example"
    await stub.post("/_stub/expect", json={"subject": "ben@e2e.example", "summary": "Ben"})
    assert (await stub.get(primary, headers=_as("at-3"))).json()["id"] == "ben@e2e.example"
    assert (await stub.get(primary, headers=_as("at-2"))).json()["id"] == "anna@e2e.example"
    assert (await stub.get(primary, headers=_as("at-4"))).status_code == 401  # none pending
    listed = (await stub.get("/calendar/v3/users/me/calendarList", headers=_as("at-3"))).json()
    assert [(c["id"], c["summary"]) for c in listed["items"]] == [("ben@e2e.example", "Ben")]
    assert (await stub.get("/_stub/subjects")).json() == {
        "anna@e2e.example": 1,
        "ben@e2e.example": 1,
    }
    assert (await stub.get("/_stub/log")).json()["requests"] == 6


async def test_events_land_per_account_and_an_edit_changes_them_as_google_would(
    stub: httpx.AsyncClient,
) -> None:
    await stub.post("/_stub/expect", json={"subject": "anna@e2e.example"})
    events = "/calendar/v3/calendars/anna@e2e.example/events"
    made = await stub.post(
        events, headers=_as("t"), json={"id": "abcde12345", "summary": "Wochenplanung"}
    )
    assert made.json()["organizer"] == {"email": "anna@e2e.example", "self": True}
    etag = made.json()["etag"]
    held = (await stub.get("/_stub/events", params={"subject": "anna@e2e.example"})).json()
    assert [e["summary"] for e in held["items"]] == ["Wochenplanung"]
    assert (await stub.get("/_stub/events", params={"subject": "x@e2e.example"})).json() == {
        "items": []
    }
    edit = {"subject": "anna@e2e.example", "summary": "Wochenplanung", "set": {"summary": "Neu"}}
    assert (await stub.post("/_stub/edit", json=edit)).json() == {"id": "abcde12345"}
    changed = (await stub.get(f"{events}/abcde12345", headers=_as("t"))).json()
    assert changed["summary"] == "Neu" and changed["etag"] != etag
    assert (await stub.post("/_stub/edit", json=edit)).status_code == 404  # no such title now
    await stub.post("/_stub/reset")
    assert (await stub.get("/_stub/subjects")).json() == {}
