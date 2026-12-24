"""Review of M5 rest Task 9 (copy a Drive file as an attachment): proofs."""

import unicodedata
from typing import Any

import pytest

from app.core.storage import LocalStorage
from app.modules.drive.copying import filename_of
from app.modules.drive.remote import RemoteFile
from app.modules.wiki.attachments import clean_filename
from tests.factories_dms import People
from tests.factories_drive import LINKS, LinkedFile, linked_file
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
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_copy import PDF, PDF_BYTES, a_page, copy
from tests.test_drive_takeover import attached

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


async def test_a_lock_set_while_the_file_is_being_stored_reaches_the_copy(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    """RA9-1: the lock is read before `Storage.put` (seconds for 25 MiB in S3), so one
    committed during it is missed: the copy is made, afterwards, open to agents."""
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    page = await a_page(people.alice, linked_file.space.id)
    original = LocalStorage.put

    async def then(self: LocalStorage, *args: Any, **kwargs: Any) -> Any:
        r = await people.bob.patch(
            f"{LINKS}/{link['id']}", json={"no_ai": True, "version": link["version"]}
        )
        assert r.status_code == 200, r.text
        return await original(self, *args, **kwargs)

    monkeypatch.setattr(LocalStorage, "put", then)
    r = await copy(people.alice, link, page)
    assert r.status_code == 201, r.text
    assert r.json()["no_ai"] is True


@pytest.mark.parametrize("letter", ["\u0958", "\ufb2c"])
def test_a_long_name_that_grows_when_normalised_still_fits(letter: str) -> None:
    """RA9-2: the name is cut to 255 before `clean_filename` normalises it to NFC, which
    can lengthen it: a file whose long name Drive allows is refused."""
    name = letter * 240
    assert len(unicodedata.normalize("NFC", name)) >= len(name)
    file = RemoteFile("f-1", name, PDF, False, 1, None, ())
    assert clean_filename(filename_of(file)).endswith(".pdf")


@pytest.mark.parametrize(("ending", "mime"), [(".pdf", PDF), ("", "application/x-none")])
def test_a_name_is_not_cut_between_a_letter_and_its_marks(ending: str, mime: str) -> None:
    """RA9-2: a mark that no longer has its letter would show on the wrong one."""
    room = 255 - len(ending)
    name = "a" * (room - 1) + "q\u0323\u0301" + "z" * 9 + ending
    file = RemoteFile("f-1", name, mime, False, 1, None, ())
    assert filename_of(file) == "a" * (room - 1) + ending


def test_a_name_of_marks_alone_is_still_cut() -> None:
    file = RemoteFile("f-1", "\u0301" * 300, PDF, False, 1, None, ())
    assert len(clean_filename(filename_of(file))) == 255
