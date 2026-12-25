"""The writing half of Google Drive (`modules/backup_drive/client.py`) against the
stub: the folder, resumable pieces, what is listed, codes."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from app.core.google_api import NotAuthorized, Throttled, Unavailable
from app.modules.backup_drive.client import CopiesClient, SessionGone
from app.modules.backup_drive.remote import SENDING
from tests.factories_backup_drive import (
    _copies_stub,
    _oauth_stub,
    access_to,
    copies_google,
    copies_stub,
    oauth_stub,
)
from tests.support.google_upload_stub import UNIT, Stored, UploadStub

__all__ = ["_copies_stub", "_oauth_stub", "copies_google", "copies_stub", "oauth_stub"]

MADE = datetime(2026, 12, 25, 3, 0, tzinfo=UTC)
KEY = "00112233aabbccdd"
MARKS = (KEY, "ffeeddccbbaa9988")


async def _upload(client: CopiesClient, folder: str, data: bytes, name: str = "a.tar") -> str:
    session = await client.begin(folder, name, MADE, MARKS, len(data))
    progress = await client.put(session, 0, data)
    assert progress.done is not None
    await client.keep(progress.done.id)
    return progress.done.id


async def test_one_folder_is_made_and_found_again_and_replaced_once_in_the_bin(
    copies_google: UploadStub,
) -> None:
    client = CopiesClient(access_to(copies_google))
    first = await client.folder(None)
    assert await client.folder(None) == first  # by its mark
    assert await client.folder(first) == first
    copies_google.state.files[first].trashed = True
    second = await client.folder(first)
    assert second != first
    assert [f.id for f in copies_google.state.folders()] == [first, second]


async def test_pieces_go_up_and_come_down_as_they_were(copies_google: UploadStub) -> None:
    client = CopiesClient(access_to(copies_google))
    folder = await client.folder(None)
    data = bytes(range(256)) * 3000  # 768,000 bytes: two units and a rest
    session = await client.begin(folder, "herd-1.tar", MADE, MARKS, len(data))
    assert (await client.standing(session)).received == 0
    assert (await client.put(session, 0, data[: 2 * UNIT])).received == 2 * UNIT
    assert (await client.standing(session)).received == 2 * UNIT
    done = (await client.put(session, 2 * UNIT, data[2 * UNIT :])).done
    assert done is not None
    assert await client.copies() == []  # not yet: nobody checked it
    assert await client.copies(SENDING) == [done]
    with pytest.raises(Unavailable):
        await client.copy(done.id)
    await client.keep(done.id)
    [copy] = await client.copies()
    assert copy == replace(done, whole=True)
    assert (copy.archive, copy.made_at, copy.key_id, copy.size) == (
        "herd-1.tar",
        MADE,
        KEY,
        len(data),
    )
    assert await client.read(copy.id, 100, 700_000) == data[100:700_000]
    await client.delete(copy.id)
    await client.delete(copy.id)  # gone already: no failure
    assert await client.copies() == []


async def test_every_page_is_read_and_a_stranger_s_file_left_out(
    copies_google: UploadStub,
) -> None:
    state = copies_google.state
    client = CopiesClient(access_to(copies_google))
    folder = await client.folder(None)
    state.page_size = 2
    made = [await _upload(client, folder, b"x", f"{n}.tar") for n in range(5)]
    marks = {"herdBackup": "copy", "key": "no key", "created": "yesterday"}
    state.files["odd"] = Stored("odd", "odd", "text/plain", marks, [folder])
    assert {copy.id for copy in await client.copies()} == set(made)


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ((403, "storageQuotaExceeded"), "backup_drive.drive_full"),
        ((403, "accessNotConfigured"), "google.account_refused"),
        ((500, "backendError"), "google.http_500"),
    ],
)
async def test_a_refusal_is_a_code(
    copies_google: UploadStub, answer: tuple[int, str], code: str
) -> None:
    client = CopiesClient(access_to(copies_google))
    folder = await client.folder(None)
    copies_google.state.script["begin"].append(answer)
    with pytest.raises(Unavailable) as failed:
        await client.begin(folder, "a.tar", MADE, MARKS, 1)
    assert failed.value.code == code


async def test_waiting_a_refused_access_and_a_lost_session_are_told_apart(
    copies_google: UploadStub,
) -> None:
    client = CopiesClient(access_to(copies_google))
    folder = await client.folder(None)
    copies_google.state.script["list"].append((403, "userRateLimitExceeded"))
    with pytest.raises(Throttled):
        await client.copies()
    session = await client.begin(folder, "a.tar", MADE, MARKS, 1)
    copies_google.state.uploads.clear()
    with pytest.raises(SessionGone):
        await client.put(session, 0, b"x")
    copies_google.state.refused.add("ya29.backup")
    with pytest.raises(NotAuthorized):
        await client.copies()
    assert "session" not in repr(session)
