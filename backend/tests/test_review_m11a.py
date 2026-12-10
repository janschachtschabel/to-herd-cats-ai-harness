"""Proofs of the module review M11a (Drive, tasks 1 to 7 together); each test fails
while its finding stands."""

from collections.abc import Iterator

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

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
from tests.factories_wiki import new_page
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import space_files, team_folder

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

SEARCH = "/api/drive/search"


@pytest.fixture
def statements(session: AsyncSession) -> Iterator[list[str]]:
    sync_conn = session.sync_session.connection()
    seen: list[str] = []

    def _note(conn, cursor, statement, *args) -> None:  # type: ignore[no-untyped-def]
        seen.append(statement)

    event.listen(sync_conn, "before_cursor_execute", _note)
    try:
        yield seen
    finally:
        event.remove(sync_conn, "before_cursor_execute", _note)


async def test_ma_1_a_folder_linked_only_on_a_trashed_page_opens_nothing_to_attach(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """MA-1: `folders_via` counts every folder link of the space, also one whose page
    lies in the trash (no list, no search and no route by id shows that link any
    more): an editor still attaches a file below it through the space's connection,
    and the file is then open to every reader of the space."""
    space_files(
        drive_google,
        linked_file,
        ("d-old", FOLDER, []),
        ("f-old", "text/plain", ["d-old"]),
    )
    page = await new_page(people.bob, linked_file.space.id, "Altes Projekt")
    folder = await people.bob.post(
        target_links("page", page["id"]),
        json={"account_id": linked_file.space_account, "file_id": "d-old"},
    )
    assert folder.status_code == 201, folder.text
    page = (await people.bob.get(f"/api/pages/{page['id']}")).json()
    trashed = await people.bob.post(
        f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
    )
    assert trashed.status_code == 204, trashed.text
    # The link is gone for everyone ...
    gone = await people.alice.get(f"/api/drive/links/{folder.json()['id']}")
    assert gone.status_code == 404
    # ... yet it still lets an editor attach what lies below it.
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-old"},
    )
    assert (r.status_code, r.json().get("error", {}).get("code")) == (404, "drive.file_not_found")


async def test_ma_2_a_search_locks_no_connection(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, statements: list[str]
) -> None:
    """MA-2: `search_plan.connections` reads the spaces' connections with
    `DriveAccountRepository.of_spaces`, which is `FOR UPDATE` (made for `end_space`):
    every search of every reader takes the row lock of each space connection."""
    await team_folder(people, linked_file, drive_google)
    statements.clear()
    found = await people.carol.get(SEARCH, params={"q": "Quartal"})
    assert found.status_code == 200, found.text
    locking = [s for s in statements if "drive_account" in s and "FOR UPDATE" in s]
    assert locking == []
