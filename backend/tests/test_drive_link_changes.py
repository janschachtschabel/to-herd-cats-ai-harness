"""Changing Drive links (plan M11 decision 7, task 4): the title's refresh, the lock
for AI and how a lock elsewhere shows, and the count on opening details. Reading and
listing: `test_drive_links.py`."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import limit
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.wiki.models import Page
from tests.factories_dms import People
from tests.factories_drive import (
    LINK_KEYS,
    LINKS,
    REPORT,
    REPORT_NAME,
    LinkedFile,
    linked_file,
    target_links,
)
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    audits,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page
from tests.support.clock import SettableClock
from tests.support.google_drive_stub import DriveStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]


def _ticket_links(files: LinkedFile) -> str:
    return target_links("ticket", files.ticket["number"])


async def test_opening_details_never_changes_the_title(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.files[REPORT].name = "Umbenannt.pdf"
    found = (await people.alice.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert found["file"]["name"] == "Umbenannt.pdf"  # today's name, for her alone
    assert found["link"]["title"] == REPORT_NAME
    listed = (await people.alice.get(_ticket_links(linked_file))).json()["items"][0]
    assert (listed["title"], listed["version"]) == (REPORT_NAME, linked_file.link["version"])


async def test_refreshing_the_title_needs_the_targets_edit_right_access_and_a_fresh_version(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.files[REPORT].name = "Bericht final.pdf"
    url = f"{LINKS}/{linked_file.link['id']}/title"
    version = linked_file.link["version"]
    r = await people.carol.post(url, json={"version": version})  # a viewer
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    r = await people.bob.post(url, json={"version": version})  # may edit, cannot open it
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    r = await people.alice.post(url, json={"version": version + 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.link_version_conflict")
    r = await people.alice.post(url, json={"version": version})
    assert r.status_code == 200, r.text
    assert (r.json()["title"], r.json()["version"]) == ("Bericht final.pdf", version + 1)


async def test_the_lock_needs_drive_moderate_and_a_fresh_version(
    people: People, linked_file: LinkedFile, session: AsyncSession
) -> None:
    url = f"{LINKS}/{linked_file.link['id']}"
    version = linked_file.link["version"]
    r = await people.alice.patch(url, json={"no_ai": True, "version": version})  # an editor
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    r = await people.bob.patch(url, json={"no_ai": True, "version": version + 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.link_version_conflict")
    r = await people.bob.patch(url, json={"no_ai": True, "version": version})
    assert r.status_code == 200, r.text
    assert (r.json()["no_ai"], r.json()["version"]) == (True, version + 1)
    entry = (await audits(session, "drive.link_locked"))[-1]
    assert entry.details == {"no_ai": True, "space_id": str(linked_file.space.id)}


async def test_a_link_to_a_file_locked_elsewhere_says_so_without_saying_where(
    people: People,
    linked_file: LinkedFile,
    make_space: MakeSpace,
    session: AsyncSession,
) -> None:
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.MODERATOR)]
    )
    page = await new_page(people.alice, south.id, "Ablage")
    r = await people.alice.post(
        target_links("page", page["id"]),
        json={"account_id": linked_file.alice_account, "file_id": REPORT},
    )
    assert r.status_code == 201, r.text
    elsewhere = r.json()
    url = _ticket_links(linked_file)
    shown = (await people.carol.get(url)).json()["items"][0]
    assert shown["locked_elsewhere"] is False
    locked = await people.alice.patch(
        f"{LINKS}/{elsewhere['id']}", json={"no_ai": True, "version": elsewhere["version"]}
    )
    assert locked.status_code == 200, locked.text
    shown = (await people.carol.get(url)).json()["items"][0]
    assert (shown["locked_elsewhere"], shown["no_ai"]) == (True, False)
    assert set(shown) == LINK_KEYS  # nothing says where
    # A link at a page locked for AI counts as locked too.
    unlocked = await people.alice.patch(
        f"{LINKS}/{elsewhere['id']}", json={"no_ai": False, "version": locked.json()["version"]}
    )
    assert unlocked.status_code == 200
    assert (await people.carol.get(url)).json()["items"][0]["locked_elsewhere"] is False
    await session.execute(update(Page).where(Page.id == uuid.UUID(page["id"])).values(no_ai=True))
    assert (await people.carol.get(url)).json()["items"][0]["locked_elsewhere"] is True
    own = (await people.alice.get(target_links("page", page["id"]))).json()["items"][0]
    assert own["locked_elsewhere"] is False  # its own page's lock is no "elsewhere"


async def test_opening_details_is_counted_and_a_refusal_asks_nothing(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = SettableClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))
    monkeypatch.setattr(limit, "LIMIT", 2)
    monkeypatch.setattr(limit, "LIMIT_CLOCK", clock)
    path = f"{LINKS}/{linked_file.link['id']}"
    for _ in range(2):
        assert (await people.alice.get(path)).status_code == 200
    asked = len(drive_google.state.requests())
    r = await people.alice.get(path)
    assert (r.status_code, r.json()["error"]["code"]) == (429, "drive.limited")
    assert int(r.headers["Retry-After"]) > 0
    assert len(drive_google.state.requests()) == asked
    assert (await people.carol.get(path)).status_code == 200  # her own count
    clock.advance(timedelta(minutes=10, seconds=1))
    assert (await people.alice.get(path)).status_code == 200
