"""Proofs of the review of M11 task 5 (folders and search): each test fails on the code
under review and states the outcome a fix must give.

- R5-1: after a connection Google refused was told, a walk and a folder's listing ask
  Google with that transaction (and its row lock) still open (I5).
- R5-2: attaching a folder through the space's connection walks it although the
  attachment is refused.
- R5-3: a guest browses her whole Google account (`drive.connect` is not asked).
- R5-4: a folder moved out of the linked folder stays searchable through the space's
  connection."""

from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import walk
from app.modules.drive.client import DriveClient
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
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import browse, children, team_folder
from tests.test_drive_search import SEARCH, hits, quarterly
from tests.test_drive_walk import walk_requests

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


async def _both_open(people: People, files: LinkedFile, stub: DriveStub) -> dict[str, Any]:
    """The team folder linked through the space's connection; alice's own connection
    opens it too."""
    link = await team_folder(people, files, stub)
    for file_id in ("d-team", "d-sub", "f-deep", "f-in"):
        stub.state.only[file_id].add(files.alice_token)
    return link


async def test_a_walk_after_a_refused_connection_holds_no_transaction(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    link = await _both_open(people, linked_file, drive_google)
    open_at: list[bool] = []
    walking = walk.folders_under

    async def noting(*args: Any, **kwargs: Any) -> walk.Walked:
        open_at.append(session.in_transaction())
        return await walking(*args, **kwargs)

    monkeypatch.setattr(walk, "folders_under", noting)
    # The instrument: with nothing refused the walk runs with no transaction open.
    r = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": link["version"]})
    assert r.status_code == 200, r.text
    assert open_at == [False]
    # Google refuses the space's connection, alice's own opens the folder.
    drive_google.state.fail(403, "insufficientPermissions")
    r = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": r.json()["version"]})
    assert r.status_code == 200, r.text
    assert open_at == [False, False]


async def test_a_listing_after_a_refused_connection_holds_no_transaction(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    link = await _both_open(people, linked_file, drive_google)
    open_at: list[bool] = []
    listing = DriveClient.children

    async def noting(self: DriveClient, *args: Any, **kwargs: Any) -> Any:
        open_at.append(session.in_transaction())
        return await listing(self, *args, **kwargs)

    monkeypatch.setattr(DriveClient, "children", noting)
    assert (await people.alice.get(children(link["id"]))).status_code == 200
    assert open_at == [False]
    drive_google.state.fail(403, "insufficientPermissions")
    assert (await people.alice.get(children(link["id"]))).status_code == 200
    assert open_at == [False, False]


async def test_a_refused_attachment_walks_nothing(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    await team_folder(people, linked_file, drive_google)  # `d-other` is never linked
    drive_google.state.add("d-other-sub", "sub", mime=FOLDER, parents=["d-other"])
    drive_google.state.only["d-other-sub"] = {linked_file.space_token}
    before = walk_requests(drive_google)
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "d-other"},
    )
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    assert walk_requests(drive_google) == before


async def test_a_guest_does_not_browse_her_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.add("root", "Meine Ablage", mime=FOLDER)
    assert (await people.alice.get(browse(linked_file.alice_account))).status_code == 200
    url = f"/api/admin/users/{people.id('alice')}"
    version = people.users["alice"].version
    r = await people.admin.patch(url, json={"system_role": "guest", "version": version})
    assert r.status_code == 200, r.text
    before = len(drive_google.state.requests())
    r = await people.alice.get(browse(linked_file.alice_account))
    assert r.status_code != 200, r.text
    assert len(drive_google.state.requests()) == before


async def test_a_folder_moved_out_of_the_linked_folder_is_no_longer_searched(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    quarterly(drive_google, "f-deep")
    assert hits(await people.carol.get(SEARCH, params={"q": "Quartal"})) == [("f-deep", link["id"])]
    # `d-sub` moves into the never linked `d-other` of the same account.
    drive_google.state.files["d-sub"].parents = ["d-other"]
    gone = await people.carol.get(children(link["id"]), params={"path": ["d-sub"]})
    assert gone.status_code == 404  # browsing checks every step
    assert hits(await people.carol.get(SEARCH, params={"q": "Quartal"})) == []
