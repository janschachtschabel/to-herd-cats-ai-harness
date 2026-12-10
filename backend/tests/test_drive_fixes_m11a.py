"""The fix wave of the module review M11a beside its proofs (`test_review_m11a.py`)."""

import pytest

from tests.factories_dms import People
from tests.factories_drive import LinkedFile, linked_file, target_links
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
from tests.factories_wiki import new_page, publish
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import space_files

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


@pytest.mark.parametrize("published", [False, True])
async def test_ma_1_a_folder_on_a_draft_is_no_way_in_a_published_one_is(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, published: bool
) -> None:
    """MA-1: a folder linked through the space's connection on a draft opens nothing
    below it to an editor; once the page is published it does."""
    space_files(
        drive_google,
        linked_file,
        ("d-page", FOLDER, []),
        ("f-page", "text/plain", ["d-page"]),
    )
    page = await new_page(people.bob, linked_file.space.id, "Projekt")
    folder = await people.bob.post(
        target_links("page", page["id"]),
        json={"account_id": linked_file.space_account, "file_id": "d-page"},
    )
    assert folder.status_code == 201, folder.text
    if published:
        await publish(people.bob, (await people.bob.get(f"/api/pages/{page['id']}")).json())
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-page"},
    )
    if published:
        assert r.status_code == 201, r.text
    else:
        assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
