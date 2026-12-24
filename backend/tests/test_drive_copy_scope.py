"""What a copy as an attachment (plan M5 rest task 9) may reach and what it carries
along: rights as for the take-over (the link as every route reads it, `page.edit` on
the page before Google is asked, a space's connection in its space alone, a file below
a folder checked at Google now), judged again before anything is stored; a file locked
anywhere is locked for AI as an attachment too (I8)."""

from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.drive import limit
from app.modules.drive.client import DriveClient
from app.modules.drive.link_repository import LinkRepository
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
from tests.test_drive_copy import PDF, PDF_BYTES, a_page, copy, refused, stored
from tests.test_drive_takeover import DOC, attached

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


async def test_copying_needs_the_link_the_page_and_drive_access(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    page = await a_page(people.alice, linked_file.space.id)
    before = len(drive_google.state.requests())
    # Whoever cannot read the link's target learns nothing of the link.
    refused(await copy(people.gast, link, page), 404, "drive.link_not_found")
    # carol reads the ticket, but sees no drafts; a published page she may not edit.
    refused(await copy(people.carol, link, page), 404, "page.not_found")
    r = await people.alice.post(
        f"/api/pages/{page['id']}/publish", json={"version": page["version"]}
    )
    assert r.status_code == 200, r.text
    assert (await copy(people.carol, link, page)).status_code == 403
    # alice's own page elsewhere is unknown to bob.
    mine = next(
        s
        for s in (await people.alice.get("/api/spaces")).json()["items"]
        if s["kind"] == "personal"
    )
    hidden = await a_page(people.alice, mine["id"])
    refused(await copy(people.bob, link, hidden), 404, "page.not_found")
    assert len(drive_google.state.requests()) == before  # all judged before Google
    # bob edits the page, but no connection of his opens alice's file.
    refused(await copy(people.bob, link, page), 404, "drive.file_not_found")
    assert await stored(session) == 0


async def test_a_file_below_a_linked_folder_is_checked_at_google_now(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)  # through the space's
    for file_id in ("f-deep", "f-in", "f-secret"):
        drive_google.state.files[file_id].content = b"Inhalt"
    page = await a_page(people.alice, linked_file.space.id)
    r = await copy(people.alice, link, page, file_id="f-deep")  # alice, an editor
    assert r.status_code == 201, r.text
    assert r.json()["filename"] == "f-deep name.txt"
    refused(await copy(people.alice, link, page, file_id="f-secret"), 404, "drive.file_not_found")
    drive_google.state.files["d-sub"].parents = ["d-other"]  # its last walk still names it
    refused(await copy(people.alice, link, page, file_id="f-deep"), 404, "drive.file_not_found")
    refused(await copy(people.alice, link, page, file_id="d-other"), 404, "drive.file_not_found")
    refused(await copy(people.alice, link, page), 422, "drive.copy_unavailable")  # the folder
    # A Google document or a folder below has no bytes either.
    drive_google.state.files["d-sub"].parents = ["d-team"]
    refused(await copy(people.alice, link, page, file_id="d-sub"), 422, "drive.copy_unavailable")
    drive_google.state.files["f-in"].mime = DOC
    refused(await copy(people.alice, link, page, file_id="f-in"), 422, "drive.copy_unavailable")


async def test_a_file_named_below_a_link_to_a_file_is_refused(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    page = await a_page(people.alice, linked_file.space.id)
    before = len(drive_google.state.requests())
    r = await copy(people.alice, linked_file.link, page, file_id="f-other")
    refused(r, 422, "drive.not_a_folder")
    assert len(drive_google.state.requests()) == before


async def test_a_spaces_connection_copies_only_into_its_space(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, make_space: MakeSpace
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    drive_google.state.files["f-in"].content = b"Inhalt"
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    page = await a_page(people.alice, south.id)
    before = len(drive_google.state.requests())
    refused(await copy(people.alice, link, page, file_id="f-in"), 404, "drive.file_not_found")
    tokens = {r.headers.get("authorization") for r in drive_google.state.requests()[before:]}
    assert f"Bearer {linked_file.space_token}" not in tokens
    # Opened by her own connection, the copy goes to any page she edits.
    drive_google.state.only["d-team"].add(linked_file.alice_token)
    drive_google.state.only["f-in"].add(linked_file.alice_token)
    assert (await copy(people.alice, link, page, file_id="f-in")).status_code == 201


@pytest.mark.parametrize("lock", ["its_own", "elsewhere", "folder", "none"])
async def test_a_locked_file_makes_a_locked_attachment(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, lock: str
) -> None:
    page = await a_page(people.alice, linked_file.space.id)
    named: dict[str, Any] = {}
    if lock == "folder":
        link = await team_folder(people, linked_file, drive_google)
        drive_google.state.files["f-in"].content = b"Inhalt"
        await _lock(people, link)
        named = {"file_id": "f-in"}
    else:
        link = await attached(people, linked_file, drive_google, "f-n", PDF, content=PDF_BYTES)
    if lock == "its_own":
        await _lock(people, link)
    elif lock == "elsewhere":
        other = await a_page(people.alice, linked_file.space.id, "Andere")
        r = await people.alice.post(
            target_links("page", other["id"]),
            json={"account_id": linked_file.alice_account, "file_id": "f-n"},
        )
        await _lock(people, r.json())
    r = await copy(people.alice, link, page, **named)
    assert r.status_code == 201, r.text
    assert r.json()["no_ai"] is (lock != "none")
    listed = await people.alice.get(f"/api/pages/{page['id']}/attachments")
    assert [i["no_ai"] for i in listed.json()["items"]] == [lock != "none"]


@pytest.mark.parametrize("policy", list(AiPolicy))
async def test_the_policy_none_of_the_links_space_locks_the_attachment(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    make_space: MakeSpace,
    session: AsyncSession,
    policy: AiPolicy,
) -> None:
    """Review M5 MB5-4: as for the take-over; any other policy is the page's space's."""
    link = await attached(people, linked_file, drive_google, "f-n", PDF, content=PDF_BYTES)
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    page = await a_page(people.alice, south.id)
    linked_file.space.ai_policy = policy
    linked_file.space.allowed_locations = (
        [DataLocation.LOCAL.value] if policy == AiPolicy.RESTRICTED else []
    )
    await session.flush()
    r = await copy(people.alice, link, page)
    assert r.status_code == 201, r.text
    assert r.json()["no_ai"] is (policy == AiPolicy.NONE)


@pytest.mark.parametrize("meanwhile", ["locked", "disconnected", "detached", "page_gone"])
async def test_what_changed_while_google_answered_counts(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    meanwhile: str,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    page = await a_page(people.alice, linked_file.space.id)
    original = DriveClient.download_to

    async def then(self: DriveClient, *args: Any, **kwargs: Any) -> None:
        await original(self, *args, **kwargs)
        if meanwhile == "locked":
            await _lock(people, link)
            return
        if meanwhile == "disconnected":
            accounts = (await people.alice.get("/api/drive/accounts")).json()["items"]
            mine = next(a for a in accounts if a["id"] == linked_file.alice_account)
            r = await people.alice.delete(
                f"/api/drive/accounts/{mine['id']}", params={"version": mine["version"]}
            )
        elif meanwhile == "detached":
            r = await people.alice.delete(f"{LINKS}/{link['id']}")
        else:
            r = await people.bob.post(
                f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
            )
        assert r.status_code < 300, r.text

    monkeypatch.setattr(DriveClient, "download_to", then)
    r = await copy(people.alice, link, page)
    if meanwhile == "locked":
        assert (r.status_code, r.json()["no_ai"]) == (201, True)
        return
    code = {
        "disconnected": "drive.file_not_found",
        "detached": "drive.link_not_found",
        "page_gone": "page.not_found",
    }[meanwhile]
    refused(r, 404, code)
    assert await stored(session) == 0


async def test_an_attached_link_locked_from_the_start_takes_the_files_lock(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    """A copy being judged waits for it (`test_drive_copy_races.py`, RA9-1)."""
    held: list[str] = []
    original = LinkRepository.hold_file

    async def noting(self: LinkRepository, file_id: str) -> None:
        held.append(file_id)
        await original(self, file_id)

    monkeypatch.setattr(LinkRepository, "hold_file", noting)
    page = await a_page(people.alice, linked_file.space.id)
    body = {"account_id": linked_file.alice_account, "file_id": "f-report", "no_ai": True}
    r = await people.alice.post(target_links("page", page["id"]), json=body)
    assert (r.status_code, held) == (201, ["f-report"]), r.text


async def test_copying_counts_with_the_details(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    page = await a_page(people.alice, linked_file.space.id)
    monkeypatch.setattr(limit, "LIMIT", 1)
    assert (await people.alice.get(f"{LINKS}/{linked_file.link['id']}")).status_code == 200
    before = len(drive_google.state.requests())
    refused(await copy(people.alice, linked_file.link, page), 429, "drive.limited")
    assert len(drive_google.state.requests()) == before
