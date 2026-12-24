"""What a take-over (plan M11 task 6) may reach and what it carries along: a locked
file makes a locked page (I8, decision 7: its own lock, its page's, the same file
locked anywhere, a locked folder above it, `drive/locks.py`); a file below a linked folder is checked
upward at Google at the moment, never by the folder's last walk (review M11 R5-4); a
space's connection makes pages only in its space (I3)."""

from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_drive import LINKS, LinkedFile, linked_file, target_links
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_spaces import MakeSpace
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_browse import team_folder
from tests.test_drive_takeover import attached, page_of, take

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


async def _lock(people: People, link: dict[str, Any]) -> None:
    r = await people.bob.patch(
        f"{LINKS}/{link['id']}", json={"no_ai": True, "version": link["version"]}
    )
    assert r.status_code == 200, r.text


async def _page(people: People, space_id: object, title: str) -> dict[str, Any]:
    r = await people.alice.post(f"/api/spaces/{space_id}/pages", json={"title": title})
    assert r.status_code == 201, r.text
    found: dict[str, Any] = r.json()
    return found


async def _on_page(people: People, files: LinkedFile, page: dict[str, Any], file_id: str) -> Any:
    r = await people.alice.post(
        target_links("page", page["id"]),
        json={"account_id": files.alice_account, "file_id": file_id},
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize("lock", ["its_own", "its_page", "elsewhere", "none"])
async def test_taking_over_a_locked_file_makes_a_locked_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, lock: str
) -> None:
    space = linked_file.space.id
    link = await attached(people, linked_file, drive_google, "f-n", "text/plain", content=b"N")
    if lock == "its_own":
        await _lock(people, link)
    elif lock == "elsewhere":
        other = await _on_page(people, linked_file, await _page(people, space, "Andere"), "f-n")
        await _lock(people, other)
    elif lock == "its_page":
        page = await _page(people, space, "Gesperrt")
        r = await people.bob.put(
            f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
        )
        assert r.status_code == 200, r.text
        link = await _on_page(people, linked_file, page, "f-n")
    r = await take(people, link, space)
    assert r.status_code == 201, r.text
    locked = lock != "none"
    assert r.json()["page"]["no_ai"] is locked
    assert r.json()["link"]["no_ai"] is locked


@pytest.mark.parametrize("policy", list(AiPolicy))
async def test_the_policy_none_of_the_links_space_locks_the_page(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    make_space: MakeSpace,
    session: AsyncSession,
    policy: AiPolicy,
) -> None:
    """Review M5 MB5-4: a space closed to AI does not open by a take-over into another
    one, as an attachment's page does not (RA4-4). Any other policy is the new space's."""
    link = await attached(people, linked_file, drive_google, "f-n", "text/plain", content=b"N")
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    linked_file.space.ai_policy = policy
    linked_file.space.allowed_locations = (
        [DataLocation.LOCAL.value] if policy == AiPolicy.RESTRICTED else []
    )
    await session.flush()
    r = await take(people, link, south.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is (policy == AiPolicy.NONE)
    assert r.json()["link"]["no_ai"] is (policy == AiPolicy.NONE)


async def test_a_file_below_a_linked_folder_is_checked_at_google_now(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)  # through the space's
    for file_id in ("f-deep", "f-in", "f-secret"):
        drive_google.state.files[file_id].content = b"Inhalt"
    space = linked_file.space.id
    r = await take(people, link, space, file_id="f-deep")  # alice, an editor
    assert r.status_code == 201, r.text
    assert r.json()["page"]["content_md"] == "Inhalt"
    source = r.json()["link"]
    assert (source["file_id"], source["via_space"]) == ("f-deep", True)
    # What was never linked: 404, as for a file that is not there.
    r = await take(people, link, space, file_id="f-secret")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    # `d-sub` moves out of the linked folder; its last walk still names it.
    drive_google.state.files["d-sub"].parents = ["d-other"]
    r = await take(people, link, space, file_id="f-deep")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    # A file directly in the folder still comes; a folder is no page.
    assert (await take(people, link, space, file_id="f-in")).status_code == 201
    r = await take(people, link, space, file_id="d-other")
    assert r.status_code == 404  # not below either
    r = await take(people, link, space)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.conversion_unavailable")


async def test_a_file_below_a_locked_folder_makes_a_locked_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    await _lock(people, link)
    r = await take(people, link, linked_file.space.id, file_id="f-in")
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is True


async def test_a_file_named_below_a_link_to_a_file_is_refused(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    before = len(drive_google.state.requests())
    r = await take(people, linked_file.link, linked_file.space.id, file_id="f-other")
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.not_a_folder")
    assert len(drive_google.state.requests()) == before


async def test_a_spaces_connection_makes_pages_only_in_its_space(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, make_space: MakeSpace
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    drive_google.state.files["f-in"].content = b"Inhalt"
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    before = len(drive_google.state.requests())
    r = await take(people, link, south.id, file_id="f-in")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    tokens = {r.headers.get("authorization") for r in drive_google.state.requests()[before:]}
    assert f"Bearer {linked_file.space_token}" not in tokens
    # Opened by her own connection, the page goes anywhere she makes pages.
    drive_google.state.only["d-team"].add(linked_file.alice_token)
    drive_google.state.only["f-in"].add(linked_file.alice_token)
    r = await take(people, link, south.id, file_id="f-in")
    assert r.status_code == 201, r.text
    assert (r.json()["page"]["space_id"], r.json()["link"]["via_space"]) == (str(south.id), False)


async def test_taking_over_counts_with_the_details(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    from app.modules.drive import limit  # noqa: PLC0415

    link = await attached(people, linked_file, drive_google, "f-n", "text/plain", content=b"N")
    monkeypatch.setattr(limit, "LIMIT", 1)
    assert (await people.alice.get(f"{LINKS}/{link['id']}")).status_code == 200
    before = len(drive_google.state.requests())
    r = await people.alice.post(page_of(link["id"]), json={"space_id": str(linked_file.space.id)})
    assert (r.status_code, r.json()["error"]["code"]) == (429, "drive.limited")
    assert len(drive_google.state.requests()) == before
