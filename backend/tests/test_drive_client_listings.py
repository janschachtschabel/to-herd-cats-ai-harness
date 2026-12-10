"""Listings, gone folders and account-wide refusals of the Drive client (review M11
task 2, R2-3, R2-4, R2-6, rulings-2). Real Google must confirm at J1 that `files.list`
answers 404 for a parent that is gone or unreadable; the stub does so by default."""

import pytest

from app.core.google_api import ACCOUNT_REFUSED, Throttled, Unavailable
from app.modules.drive.client import DriveClient, FileUnavailable
from app.modules.drive.remote import RemoteFile
from tests.factories_drive import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_stub,
    fixed_access,
    oauth_stub,
)
from tests.support.google_drive_query import Item, parse
from tests.support.google_drive_stub import FOLDER, DriveStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]


def _client(stub: DriveStub) -> DriveClient:
    return DriveClient(fixed_access(stub)[0], base=stub.base)


def _lists(stub: DriveStub) -> int:
    return sum(1 for r in stub.state.requests() if r.path.endswith("/files"))


async def test_the_children_of_a_gone_or_unreadable_folder_are_unavailable(
    drive_egress: DriveStub,
) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER)
    state.add("folderF1", "Fremd", mime=FOLDER)
    state.forbidden = {"folderF1"}
    client = _client(drive_egress)
    assert (await client.children("folderA1", None)).files == ()
    for gone in ("folderG1", "folderF1"):
        with pytest.raises(FileUnavailable):
            await client.children(gone, None)
    state.fail(500)
    with pytest.raises(Unavailable) as outage:  # an outage stays an outage
        await client.children("folderA1", None)
    assert outage.value.code == "google.http_500"


async def test_a_search_drops_a_gone_folder_and_asks_again(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER)
    state.add("folderB1", "Recht", mime=FOLDER)
    state.add("hitA0001", "Plan A", parents=["folderA1"], content=b"Budget 2027")
    state.add("hitB0001", "Plan B", parents=["folderB1"], content=b"Budget Recht")
    client = _client(drive_egress)
    found = await client.search("Budget", ["folderA1", "folderG1", "folderB1"], None)
    assert [f.id for f in found.files] == ["hitA0001", "hitB0001"]
    assert not found.truncated  # the gone folder was settled: nothing is missing
    assert found.dropped == ("folderG1",)  # later pages are asked without it
    assert _lists(drive_egress) == 2
    second = state.requests()[-1].query["q"]
    assert "folderG1" not in second and "folderA1" in second and "folderB1" in second


async def test_what_a_search_cannot_settle_makes_it_truncated(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER)
    state.add("hitA0001", "Plan A", parents=["folderA1"], content=b"Budget")
    client = _client(drive_egress)
    # Gone folders only: settled, nothing left to ask.
    none = await client.search("Budget", ["folderG1", "folderG2"], None)
    assert none.files == () and not none.truncated and _lists(drive_egress) == 1
    # A folder Google says nothing about: left out, the answer says so.
    state.log.clear()
    state.unreadable = {"folderU1"}
    found = await client.search("Budget", ["folderA1", "folderU1"], None)
    assert [f.id for f in found.files] == ["hitA0001"] and found.truncated
    assert found.dropped == ("folderU1",)
    # A later page whose folder went meanwhile: cannot be asked again without
    # repeating the first page.
    gone_later = await client.search("Budget", ["folderG1"], "p1")
    assert gone_later.files == () and gone_later.truncated
    # Asking to wait is never a gone folder.
    state.fail(429, None, retry_after="5")
    with pytest.raises(Throttled):
        await client.search("Budget", ["folderA1"], None)


async def test_an_incomplete_search_is_truncated_and_corpora_count(
    drive_egress: DriveStub,
) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER, shared_drive=True)
    state.add("hitA0001", "Plan", parents=["folderA1"], content=b"Budget", shared_drive=True)
    client = _client(drive_egress)
    found = await client.search("Budget", ["folderA1"], None)
    assert [f.id for f in found.files] == ["hitA0001"] and not found.truncated
    asked = state.requests()[-1].query
    assert asked["corpora"] == "allDrives" and "incompleteSearch" in asked["fields"]
    state.incomplete = True
    assert (await client.search("Budget", ["folderA1"], None)).truncated
    assert (await client.children("folderA1", None)).truncated


def test_the_stub_honours_corpora() -> None:
    from tests.support.google_drive_stub import DriveStubState, _listing  # noqa: PLC0415

    state = DriveStubState()
    state.add("folderA1", "Team", mime=FOLDER, shared_drive=True)
    state.add("fileA001", "Plan", parents=["folderA1"], shared_drive=True)
    flags = {"supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
    query = {**flags, "q": "'folderA1' in parents"}
    status, user = _listing(state, {**query, "corpora": "user"})
    assert status == 200 and user["files"] == []
    status, every = _listing(state, {**query, "corpora": "allDrives"})
    assert status == 200 and [f["id"] for f in every["files"]] == ["fileA001"]
    assert _listing(state, {**query, "corpora": "everything"})[0] == 400
    assert _listing(state, {**query, "corpora": "drive"})[0] == 400  # needs a driveId


def test_full_text_matches_whole_words_and_word_prefixes() -> None:
    item = Item("Bericht.txt", "Die Projektplanung für das Budget 2027", (), False, "text/plain")
    for needle, hit in [
        ("Projektplanung", True),
        ("projekt", True),  # a word's prefix
        ("budget 2027", True),  # a phrase of whole words
        ("Bericht", True),  # the name counts too
        ("planung", False),  # inside a word: Drive does not match it
        ("udget", False),
        ("das Budg", True),
        ("Budget das", False),
    ]:
        assert parse(f"fullText contains '{needle}'", [])(item) is hit, needle


async def test_exporting_a_file_that_is_no_google_document_is_unavailable(
    drive_egress: DriveStub,
) -> None:
    drive_egress.state.add("textA001", "Notiz.txt", content=b"x")
    file = RemoteFile("textA001", "x", "text/plain", False, 1, None, ())
    with pytest.raises(FileUnavailable):
        await _client(drive_egress).export(file, "text/plain", 1024)


@pytest.mark.parametrize("reason", ["accessNotConfigured", "domainPolicy"])
async def test_an_account_wide_refusal_is_never_no_such_file(
    drive_egress: DriveStub, reason: str
) -> None:
    state = drive_egress.state
    state.add("textA001", "Notiz.txt", content=b"x")
    client = _client(drive_egress)
    file = RemoteFile("textA001", "x", "text/plain", False, 1, None, ())
    for ask in (
        lambda: client.get("textA001"),
        lambda: client.download(file, 1024),
        lambda: client.children("folderA1", None),
    ):
        state.fail(403, reason)
        with pytest.raises(Unavailable) as refused:
            await ask()
        assert refused.value.code == ACCOUNT_REFUSED
