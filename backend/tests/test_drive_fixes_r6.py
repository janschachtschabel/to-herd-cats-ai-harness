"""The fix wave of the M11 task 6 review (`review-task-6.md`, rulings `rulings-6-12.md`):
R6-1 (a locked folder anywhere above the file locks the page: `drive/locks.py`), R6-3
(Google's export limit is "too large", never "not found"). R6-2 and RC5-1 are proven
in `test_review_m11_task6.py`."""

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
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import space_files
from tests.test_drive_takeover import DOC, attached, take
from tests.test_review_m11_task6 import _linked_and_locked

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


async def test_a_document_beyond_googles_export_limit_is_too_large(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    exports = {"text/markdown": b"# Gross"}
    link = await attached(people, linked_file, drive_google, "g-huge", DOC, exports=exports)
    drive_google.state.export_too_large.add("g-huge")
    r = await take(people, link, linked_file.space.id)
    assert (r.status_code, r.json()["error"]["code"]) == (413, "drive.file_too_large")


async def test_a_locked_folder_beyond_the_live_walk_locks_by_its_stored_walk(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """`f-x` lies eight folders below `d8`, which is linked and locked: the live walk
    up from `f-x` stops after five `files.get`, but `d8`'s own walk holds the folders
    five levels below it, one of which the live walk met."""
    chain = [f"d{n}" for n in range(1, 9)]  # d1 holds f-x, d8 is the top
    space_files(
        drive_google,
        linked_file,
        *[(d, FOLDER, [chain[i + 1]] if i + 1 < len(chain) else []) for i, d in enumerate(chain)],
        ("f-x", "text/plain", ["d1"]),
    )
    drive_google.state.files["f-x"].content = b"Inhalt"
    await _linked_and_locked(people, linked_file, "d8")
    r = await people.bob.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-x"},
    )
    assert r.status_code == 201, r.text
    r = await take(people, r.json(), linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is True


async def test_an_unlocked_chain_makes_an_unlocked_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    space_files(
        drive_google,
        linked_file,
        ("d-a", FOLDER, []),
        ("d-b", FOLDER, ["d-a"]),
        ("f-y", "text/plain", ["d-b"]),
    )
    drive_google.state.files["f-y"].content = b"Inhalt"
    r = await people.bob.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-y"},
    )
    assert r.status_code == 201, r.text
    r = await take(people, r.json(), linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is False
