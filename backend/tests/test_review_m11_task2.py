"""Review of M11 task 2 (the Google REST core and the Drive client): proofs of the
findings in `.superpowers/sdd/m11/review-task-2.md`. Each test states what should
hold and fails on the reviewed head `823b382`."""

from collections.abc import AsyncIterator

import httpx
import pytest

from app.core import google_transport
from app.core.google_api import Throttled
from app.modules.calendars.sync.google.client import GoogleClient
from app.modules.calendars.sync.provider import Access
from app.modules.drive.client import DriveClient, FileUnavailable
from tests.factories_drive import (
    _drive_stub,
    _oauth_stub,
    drive_egress,
    drive_stub,
    fixed_access,
    oauth_stub,
)
from tests.support.google_drive_stub import DriveStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]


class _Empty(httpx.AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        return
        yield b""  # pragma: no cover


async def test_r2_1_an_empty_answer_marked_packed_is_still_an_empty_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R2-1: before the lift (httpx's own decoder) a 204 that names `Content-Encoding:
    gzip` and sends no body was an empty answer, e.g. a delete done; the lifted reader
    calls it `calendar_sync.encoding`, a failed round."""

    def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(204, headers={"content-encoding": "gzip"}, stream=_Empty())

    monkeypatch.setattr(
        google_transport,
        "http_client",
        lambda timeout: httpx.AsyncClient(transport=httpx.MockTransport(answer)),
    )
    access = Access({"Authorization": "Bearer t"}, ("https://www.googleapis.com",), None)
    async with GoogleClient("https://www.googleapis.com/calendar/v3", access) as client:
        reply = await client.send("DELETE", "/calendars/c/events/e")
    assert reply.status == 204 and reply.data is None


async def test_r2_2_a_refusal_is_judged_whatever_the_content_cap(
    drive_egress: DriveStub,
) -> None:
    """R2-2: the error answer of a download or export is read under the caller's
    `max_bytes` for the content; with a small cap Google asking to wait, or a file
    that is not hers, comes out as `TooLarge`."""
    stub = drive_egress
    stub.state.add("small1", "Notiz.txt", content=b"hallo")
    access, _ = fixed_access(stub)
    client = DriveClient(access, base=stub.base)
    file = await client.get("small1")
    assert file is not None
    assert await client.download(file, 16) == b"hallo"
    stub.state.fail(403, "userRateLimitExceeded")
    with pytest.raises(Throttled):
        await client.download(file, 16)
    stub.state.forbidden = {"small1"}
    with pytest.raises(FileUnavailable):
        await client.download(file, 16)
