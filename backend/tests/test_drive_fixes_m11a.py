"""The fix wave of the module review M11a beside its proofs (`test_review_m11a.py`)."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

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


async def _shared_via_space(people: People, files: LinkedFile, stub: DriveStub) -> str:
    """`f-both` (open to every token) attached to the ticket through the space's
    connection by bob; the link's id. Alice's details ask the space's connection first,
    then her own."""
    stub.state.add("f-both", "f-both name", mime="text/plain")
    r = await people.bob.post(
        target_links("ticket", files.ticket["number"]),
        json={"account_id": files.space_account, "file_id": "f-both"},
    )
    assert r.status_code == 201, r.text
    link_id: str = r.json()["id"]
    return link_id


async def test_ma_4_a_failing_connection_lets_the_next_one_open_the_file(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link_id = await _shared_via_space(people, linked_file, drive_google)
    drive_google.state.fail(500)  # the space's connection, asked first
    r = await people.alice.get(f"{LINKS}/{link_id}")
    assert r.status_code == 200, r.text
    assert r.json()["access"] is True and r.json()["file"] is not None


async def test_ma_4_a_refusal_is_told_when_every_connection_fails(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    link_id = await _shared_via_space(people, linked_file, drive_google)
    drive_google.state.fail(403, "insufficientPermissions")  # the space's: refused
    drive_google.state.fail(500)  # alice's own: a passing failure
    r = await people.alice.get(f"{LINKS}/{link_id}")
    assert r.status_code == 502, r.text
    state = await session.scalar(
        text("SELECT state FROM drive_account WHERE id = :i"), {"i": linked_file.space_account}
    )
    assert state == "needs_reconnect"
