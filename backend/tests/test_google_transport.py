"""The shared Google transport's reading of packed answers (review M11 task 2, R2-1,
rulings-2): an answer without a body is empty whatever `Content-Encoding` says; gzip,
zlib-wrapped and raw deflate are read; any other packing is refused. And the calendar
client's codes for the transport's failures are literals (R2-5)."""

import gzip
import re
import zlib
from collections.abc import AsyncIterator

import httpx
import pytest

from app.core import google_transport
from app.core.google_transport import Unavailable, send
from app.modules.calendars.sync.google import client as calendar_client

TEXT = b'{"items": []}' * 50


class _Chunks(httpx.AsyncByteStream):
    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = chunks

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for chunk in self.chunks:
            yield chunk


def _raw_deflate(data: bytes) -> bytes:
    packer = zlib.compressobj(wbits=-zlib.MAX_WBITS)
    return packer.compress(data) + packer.flush()


async def _read(encoding: str, chunks: list[bytes], status: int = 200) -> bytes:
    def answer(request: httpx.Request) -> httpx.Response:
        headers = {"content-encoding": encoding} if encoding else {}
        return httpx.Response(status, headers=headers, stream=_Chunks(chunks))

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as http:
        found = await send(
            http,
            "GET",
            "https://www.googleapis.com/x",
            headers={},
            request_seconds=5,
            max_bytes=1_000_000,
        )
    return found.body


@pytest.mark.parametrize("encoding", ["gzip", "deflate", "x-gzip", ""])
async def test_an_answer_without_a_body_is_empty_whatever_its_packing(encoding: str) -> None:
    assert await _read(encoding, []) == b""
    assert await _read(encoding, [], status=204) == b""


@pytest.mark.parametrize(
    ("encoding", "packed"),
    [
        ("gzip", gzip.compress(TEXT)),
        ("deflate", zlib.compress(TEXT)),
        ("deflate", _raw_deflate(TEXT)),
    ],
)
async def test_gzip_and_both_deflate_forms_are_read(encoding: str, packed: bytes) -> None:
    assert await _read(encoding, [packed]) == TEXT
    # One byte at a time: the form is told from the first two bytes, never guessed early.
    assert await _read(encoding, [packed[i : i + 1] for i in range(len(packed))]) == TEXT


async def test_a_broken_or_unknown_packing_is_refused() -> None:
    for encoding, chunks in [
        ("br", [b"\x1b\x00"]),
        ("gzip", [gzip.compress(TEXT)[:20]]),
        ("deflate", [zlib.compress(TEXT)[:-6]]),
        ("deflate", [zlib.compress(TEXT) + b"more"]),
    ]:
        with pytest.raises(Unavailable) as failed:
            await _read(encoding, chunks)
        assert failed.value.code == "google.encoding"


def test_the_calendar_names_each_transport_failure_by_a_literal() -> None:
    codes = calendar_client.TRANSPORT_CODES
    assert codes == {
        "google.blocked": "calendar_sync.blocked",
        "google.timeout": "calendar_sync.timeout",
        "google.tls": "calendar_sync.tls",
        "google.unreachable": "calendar_sync.unreachable",
        "google.encoding": "calendar_sync.encoding",
    }
    with open(google_transport.__file__ or "", encoding="utf-8") as text:
        raised = set(re.findall(r'Unavailable\("(google\.[a-z_]+)"\)', text.read()))
    assert raised and raised <= set(codes)
