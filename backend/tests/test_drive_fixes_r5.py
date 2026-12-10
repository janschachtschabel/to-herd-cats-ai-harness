"""The fixes of the M11 task 5 review beyond its proofs (`test_review_m11_task5.py`):

- R5-1: a refused connection told during the asking stays told even when the request
  then fails.
- R5-2: an attachment the target has no room for walks nothing either.
- R5-3: browsing one's own account needs `drive.connect`: a guest and the switch off
  read it as not there (404 `drive.account_not_found`).
- R5-4: the upward check of the search stays within its budget, follows at most five
  steps and says what it left unjudged."""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import search_check
from app.modules.drive.remote import RemoteFile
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
from tests.factories_integrations import switch_on
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import browse, team_folder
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


async def test_a_connection_refused_on_a_walk_stays_told_when_the_walk_fails(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    # Google refuses the space's connection; alice has no access of hers to the folder.
    drive_google.state.fail(403, "insufficientPermissions")
    r = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": link["version"]})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    state = await session.scalar(
        text("SELECT state FROM drive_account WHERE id = :i"), {"i": linked_file.space_account}
    )
    assert state == "needs_reconnect"


async def test_a_folder_linked_already_is_not_walked_again_by_attaching(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    await team_folder(people, linked_file, drive_google)
    before = walk_requests(drive_google)
    r = await people.bob.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "d-team"},
    )
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.link_exists")
    assert walk_requests(drive_google) == before


async def test_browsing_her_account_needs_drive_connect(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.add("root", "Meine Ablage", mime=FOLDER)
    mine = browse(linked_file.alice_account)
    assert (await people.alice.get(mine)).status_code == 200
    await switch_on(people.admin, drive=False, mail=None)
    before = len(drive_google.state.requests())
    r = await people.alice.get(mine)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    url = f"/api/admin/users/{people.id('alice')}"
    await switch_on(people.admin, drive=True, mail=None)
    r = await people.admin.patch(
        url, json={"system_role": "guest", "version": people.users["alice"].version}
    )
    assert r.status_code == 200, r.text
    r = await people.alice.get(mine)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    assert len(drive_google.state.requests()) == before


class _Tree:
    """A client whose `get` answers from parents given, counting the calls."""

    def __init__(self, parents: dict[str, Sequence[str]]) -> None:
        self.parents = parents
        self.asked: list[str] = []

    async def get(self, file_id: str) -> RemoteFile | None:
        self.asked.append(file_id)
        if file_id not in self.parents:
            return None
        found = tuple(self.parents[file_id])
        return RemoteFile(file_id, "x", FOLDER, True, None, None, found)


async def test_the_upward_check_stays_within_its_steps_and_its_budget() -> None:
    chain = {"d1": ["root"], "d2": ["d1"], "d3": ["d2"], "d4": ["d3"], "d5": ["d4"]}
    chain |= {"d6": ["d5"], "moved": ["elsewhere"], "elsewhere": []}
    tree: Any = _Tree(chain)
    roots = {"root": "root", "d5": "root", "d6": "root", "moved": "root", "gone": "root"}
    checked = await search_check.still_below(tree, roots)
    # The linked folder itself asks nothing; five steps reach it, six do not.
    assert checked.below == frozenset({"root", "d5"}) and checked.unjudged is False
    assert len(tree.asked) == len(set(tree.asked))  # each folder asked once
    # Shared ancestors are asked once; a spent budget leaves the rest unjudged.
    small: Any = _Tree(chain)
    spent = await search_check.still_below(small, {"d5": "root", "moved": "root"}, calls=5)
    assert spent.below == frozenset({"d5"}) and spent.unjudged is True
    assert len(small.asked) == 5
