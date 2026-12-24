"""The read-only Drive client (plan M11 task 2, decisions 7 to 9): shared drives on every
call, the search text as text, ids of one form only, forbidden like missing, nothing of
a file in a log or an error."""

import io
import logging
import re
from datetime import UTC, datetime

import pytest

from app.core.google_api import GoogleError, Throttled, TooLarge, Unavailable
from app.core.logging import QUIET_LOGGERS
from app.modules.drive import ids
from app.modules.drive.client import (
    MAX_FOLDERS,
    DriveClient,
    FileUnavailable,
    InvalidQuery,
)
from app.modules.drive.ids import InvalidId
from app.modules.drive.remote import RemoteFile
from tests.factories_drive import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_stub,
    fixed_access,
    oauth_stub,
)
from tests.support.google_drive_stub import FOLDER, DriveStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]

DOC = "application/vnd.google-apps.document"
SECRET_NAME = "Geheimplan Übernahme Q4.docx"


def _client(stub: DriveStub) -> DriveClient:
    access, _ = fixed_access(stub)
    return DriveClient(access, base=stub.base)


async def test_files_of_shared_drives_are_found(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    assert state.all_drives  # the stub refuses any request without the parameters
    state.add("folderA1", "Team", mime=FOLDER, shared_drive=True)
    state.add("fileB222", "Plan.txt", parents=["folderA1"], content=b"Plan", shared_drive=True)
    client = _client(drive_egress)
    found = await client.get("fileB222")
    assert found == RemoteFile(
        id="fileB222",
        name="Plan.txt",
        mime="text/plain",
        is_folder=False,
        size=4,
        modified=datetime(2026, 12, 1, 9, 30, tzinfo=UTC),
        parents=("folderA1",),
    )
    assert (await client.get("folderA1")).is_folder  # type: ignore[union-attr]
    listing = await client.children("folderA1", None)
    assert [f.id for f in listing.files] == ["fileB222"] and listing.next_page is None
    hits = await client.search("Plan", ["folderA1"], None)
    assert [f.id for f in hits.files] == ["fileB222"]
    assert found is not None
    assert await client.download(found, 1024) == b"Plan"
    state.add("docShar1", "Konzept", mime=DOC, shared_drive=True, exports={"text/plain": b"K"})
    doc = await client.get("docShar1")
    assert doc is not None
    assert await client.export(doc, "text/plain", 1024) == b"K"
    assert state.requests()[-1].query == {"mimeType": "text/plain"}  # all it takes
    for logged in state.requests()[:-1]:
        assert logged.query["supportsAllDrives"] == "true"
        if logged.path.endswith("/files"):
            assert logged.query["includeItemsFromAllDrives"] == "true"
            assert logged.query["corpora"] == "allDrives"


async def test_children_come_in_pages(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER)
    for n in range(5):
        state.add(f"file{n:04d}", f"Datei {n}", parents=["folderA1"])
    state.add("elsewhere1", "Fremd", parents=["folderZZ"])
    client = DriveClient(fixed_access(drive_egress)[0], base=drive_egress.base, page_size=2)
    seen, page = [], None
    for _ in range(5):
        listing = await client.children("folderA1", page)
        seen += [f.id for f in listing.files]
        page = listing.next_page
        if page is None:
            break
    assert seen == [f"file{n:04d}" for n in range(5)]
    assert "'folderA1' in parents" in state.requests()[0].query["q"]


async def test_a_quote_or_backslash_in_the_search_text_stays_text(
    drive_egress: DriveStub,
) -> None:
    state = drive_egress.state
    state.add("folderA1", "Team", mime=FOLDER)
    tricky = "it's a\\b' or name contains '"
    state.add("hit00001", "Treffer", parents=["folderA1"], content=f"x {tricky} y".encode())
    state.add("miss0001", "Anderes", parents=["folderA1"], content=b"nichts davon")
    hits = await _client(drive_egress).search(tricky, ["folderA1"], None)
    assert [f.id for f in hits.files] == ["hit00001"]
    assert state.searched == [tricky]  # one text, read back as it was given
    with pytest.raises(InvalidQuery):  # a control character never reaches a query
        await _client(drive_egress).search("a\nb", ["folderA1"], None)
    with pytest.raises(InvalidQuery):
        await _client(drive_egress).search("   ", ["folderA1"], None)


async def test_a_search_stays_within_its_bounds(drive_egress: DriveStub) -> None:
    client = _client(drive_egress)
    many = [f"folder{n:03d}" for n in range(MAX_FOLDERS + 1)]
    with pytest.raises(InvalidQuery):
        await client.search("Plan", many, None)
    long_ids = [f"{n:03d}" + "f" * 125 for n in range(MAX_FOLDERS)]
    with pytest.raises(InvalidQuery):  # 40 ids of 128 characters exceed 4,000
        await client.search("Plan", long_ids, None)
    assert not ids.fits("Plan", long_ids) and ids.fits("Plan", many[:MAX_FOLDERS])
    with pytest.raises(InvalidQuery):
        await client.search("Plan", [], None)
    assert drive_egress.state.log == []


@pytest.mark.parametrize(
    "bad",
    ["", "../files", "a b", "abc\n", "abc'", "f" * 129, "ä" * 10, "abc/def", "abc?x=1"],
)
async def test_an_id_of_another_form_never_reaches_a_url(drive_egress: DriveStub, bad: str) -> None:
    with pytest.raises(InvalidId):
        ids.file_id(bad)
    client = _client(drive_egress)
    with pytest.raises(InvalidId):
        await client.get(bad)
    with pytest.raises(InvalidId):
        await client.children(bad, None)
    with pytest.raises(InvalidId):
        await client.search("Plan", [bad], None)
    with pytest.raises(InvalidId):
        await client.children("folderA1", "page\ntoken")
    assert drive_egress.state.log == []
    assert ids.file_id("aZ0_-" * 25 + "abc") == "aZ0_-" * 25 + "abc"


def test_web_links_are_built_from_the_id() -> None:
    assert ids.web_link("abc_DEF-1", False) == "https://drive.google.com/file/d/abc_DEF-1/view"
    assert ids.web_link("abc_DEF-1", True) == "https://drive.google.com/drive/folders/abc_DEF-1"
    with pytest.raises(InvalidId):
        ids.web_link("x/../y", False)


async def test_forbidden_and_missing_files_look_the_same(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("secret01", SECRET_NAME, content=b"geheim")
    state.forbidden = {"secret01"}
    client = _client(drive_egress)
    assert await client.get("secret01") is None
    assert await client.get("missing1") is None
    file = RemoteFile("secret01", "x", "text/plain", False, 6, None, ())
    with pytest.raises(FileUnavailable) as one:
        await client.download(file, 1024)
    gone = RemoteFile("missing1", "x", "text/plain", False, 6, None, ())
    with pytest.raises(FileUnavailable) as other:
        await client.download(gone, 1024)
    assert one.value.code == other.value.code == "google.file_unavailable"
    state.fail(403, "rateLimitExceeded")
    with pytest.raises(Throttled):  # waiting is never "no such file"
        await client.get("secret01")


async def test_exports_and_downloads_are_bounded(drive_egress: DriveStub) -> None:
    state = drive_egress.state
    state.add("docA0001", "Konzept", mime=DOC, exports={"text/markdown": b"# Konzept\n"})
    state.add("textA001", "Notiz.txt", content=b"x" * 3000)
    client = _client(drive_egress)
    doc = await client.get("docA0001")
    assert doc is not None and doc.size is None
    assert await client.export(doc, "text/markdown", 1024) == b"# Konzept\n"
    with pytest.raises(Unavailable) as refused:  # a type Google does not export it as
        await client.export(doc, "text/csv", 1024)
    assert refused.value.code == "google.http_400"
    text = await client.get("textA001")
    assert text is not None
    asked = len(state.log)
    with pytest.raises(TooLarge):  # its size says so: nothing is asked
        await client.download(text, 1024)
    assert len(state.log) == asked
    unsized = RemoteFile("textA001", "x", "text/plain", False, None, None, ())
    with pytest.raises(TooLarge):  # a size it did not tell: counted while read
        await client.download(unsized, 1024)
    with pytest.raises(ValueError):
        await client.export(doc, "text/markdown\r\nX: y", 1024)


@pytest.mark.parametrize("packed", [False, True])
async def test_a_download_goes_into_a_file_slice_by_slice(
    drive_egress: DriveStub, packed: bool
) -> None:
    """`download_to` (plan M5 rest task 9): the bytes reach the file, never an answer."""
    state = drive_egress.state
    content = bytes(range(256)) * 1024
    state.add("fileA001", "Bericht.pdf", mime="application/pdf", content=content)
    client = _client(drive_egress)
    file = await client.get("fileA001")
    assert file is not None
    state.packed = packed
    into = io.BytesIO()
    assert await client.download_to(file, into, len(content), seconds=20.0) is None
    assert into.getvalue() == content
    assert state.requests()[-1].query == {"supportsAllDrives": "true", "alt": "media"}


async def test_a_download_into_a_file_is_bounded_and_takes_no_error_text(
    drive_egress: DriveStub,
) -> None:
    state = drive_egress.state
    state.add("textA001", "Notiz.txt", content=b"x" * 3000)
    client = _client(drive_egress)
    text = await client.get("textA001")
    assert text is not None
    asked = len(state.log)
    with pytest.raises(TooLarge):  # its size says so: nothing is asked
        await client.download_to(text, io.BytesIO(), 1024, seconds=20.0)
    assert len(state.log) == asked
    unsized = RemoteFile("textA001", "x", "text/plain", False, None, None, ())
    into = io.BytesIO()
    with pytest.raises(TooLarge):  # counted while read
        await client.download_to(unsized, into, 1024, seconds=20.0)
    assert len(into.getvalue()) <= 1024
    gone = RemoteFile("missing1", "x", "text/plain", False, 6, None, ())
    into = io.BytesIO()
    with pytest.raises(FileUnavailable):
        await client.download_to(gone, into, 1024, seconds=20.0)
    assert into.getvalue() == b""


async def test_no_file_name_reaches_a_log_or_an_error(
    drive_egress: DriveStub, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    for name in QUIET_LOGGERS:  # as `configure_logging` holds the HTTP clients' lines
        caplog.set_level(logging.WARNING, logger=name)
    state = drive_egress.state
    state.add("folderA1", "Ordner " + SECRET_NAME, mime=FOLDER)
    state.add("secret01", SECRET_NAME, parents=["folderA1"], content=b"x" * 4000)
    client = _client(drive_egress)
    file = await client.get("secret01")
    assert file is not None and file.name == SECRET_NAME
    await client.children("folderA1", None)
    await client.search("Geheimplan", ["folderA1"], None)
    errors: list[GoogleError] = []
    unsized = RemoteFile("secret01", SECRET_NAME, "text/plain", False, None, None, ())
    try:
        await client.download(unsized, 10)  # too large
    except GoogleError as failed:
        errors.append(failed)
    try:
        await client.export(file, "text/csv", 10)  # not exported as that
    except GoogleError as failed:
        errors.append(failed)
    state.fail(500)
    try:
        await client.get("secret01")
    except GoogleError as failed:
        errors.append(failed)
    assert len(errors) == 3
    for error in errors:
        assert re.fullmatch(r"google\.[a-z0-9_]+", error.code)
        assert "Geheimplan" not in f"{error} {error!r} {error.args}"
    assert "Geheimplan" not in caplog.text and "secret01" not in caplog.text
