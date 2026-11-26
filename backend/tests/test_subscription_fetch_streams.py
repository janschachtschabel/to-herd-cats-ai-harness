"""A subscription's packed answer ends where its stream ends (review M10 task 8b,
R8b-1), the bytes as sent count against the limit, and a redirect to another host is
asked without the stored host's ETag (R8b-8)."""

import gzip
import zlib

import pytest

from app.core.config import get_settings
from app.modules.calendars.subscription_fetch import Fetched, FetchFailed, fetch
from app.version import app_version
from tests.support.ics_stub import Answer, IcsStub

ICS = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//t//t//EN\r\nEND:VCALENDAR\r\n"


async def _code(stub: IcsStub, path: str, etag: str | None = None) -> str:
    with pytest.raises(FetchFailed) as failed:
        await fetch(stub.url(path), etag=etag, settings=get_settings())
    return failed.value.code


def _sent_as(encoding: str, body: bytes) -> Answer:
    return Answer(body=body, headers={"content-encoding": encoding})


async def test_anything_after_a_packed_stream_fails_as_encoding(ics_egress: IcsStub) -> None:
    shapes = {
        "trailing bytes": _sent_as("gzip", gzip.compress(ICS) + b"junk"),
        "a second member": _sent_as("gzip", gzip.compress(ICS) + gzip.compress(ICS)),
        "deflate padding": _sent_as("deflate", zlib.compress(ICS) + b"\0" * 10),
        "cut short": _sent_as("gzip", gzip.compress(ICS * 50)[:-20]),
        "deflate cut short": _sent_as("deflate", zlib.compress(ICS * 50)[:-10]),
    }
    for name, answer in shapes.items():
        ics_egress.state.serve("/t.ics", answer)
        assert await _code(ics_egress, "/t.ics") == "subscription.encoding", name
    ics_egress.state.serve("/t.ics", _sent_as("gzip", gzip.compress(ICS)))
    assert await fetch(ics_egress.url("/t.ics"), etag=None, settings=get_settings()) == (
        Fetched(ICS, None)
    )


async def test_the_bytes_as_sent_count_against_the_limit(
    ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "calendar_import_max_bytes", 4096)
    # gzip of random-looking bytes is larger than what it holds: over the limit sent
    noise = bytes((i * 7919 + 13) % 251 for i in range(4090))
    packed = gzip.compress(noise, compresslevel=0)
    assert len(packed) > 4096 >= len(noise)
    ics_egress.state.serve("/t.ics", _sent_as("gzip", packed))
    assert await _code(ics_egress, "/t.ics") == "subscription.too_large"


async def test_a_redirect_to_another_host_is_asked_without_the_etag(
    ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", "ics.test, other.test")
    ics_egress.state.serve(
        "/a.ics", Answer(status=302, headers={"location": ics_egress.url("/b.ics", "other.test")})
    )
    ics_egress.state.serve("/b.ics", Answer(body=ICS))
    got = await fetch(ics_egress.url("/a.ics"), etag='"v1"', settings=get_settings())
    assert got == Fetched(ICS, None)
    [first] = ics_egress.state.requests("/a.ics")
    [second] = ics_egress.state.requests("/b.ics")
    assert first["if-none-match"] == '"v1"' and "if-none-match" not in second
    # a redirect on the same host keeps it
    ics_egress.state.serve("/a.ics", Answer(status=302, headers={"location": "/c.ics"}))
    ics_egress.state.serve("/c.ics", Answer(body=ICS))
    await fetch(ics_egress.url("/a.ics"), etag='"v1"', settings=get_settings())
    assert ics_egress.state.requests("/c.ics")[0]["if-none-match"] == '"v1"'


async def test_an_etag_from_another_host_is_not_kept(
    ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Module review M10a (nit): the ETag kept is only ever sent to the stored host,
    so one answered by a redirect's target on another host is dropped."""
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", "ics.test, other.test")
    ics_egress.state.serve(
        "/a.ics", Answer(status=302, headers={"location": ics_egress.url("/b.ics", "other.test")})
    )
    ics_egress.state.serve("/b.ics", Answer(body=ICS, headers={"etag": '"theirs"'}))
    got = await fetch(ics_egress.url("/a.ics"), etag=None, settings=get_settings())
    assert got == Fetched(ICS, None)
    ics_egress.state.serve("/a.ics", Answer(status=302, headers={"location": "/c.ics"}))
    ics_egress.state.serve("/c.ics", Answer(body=ICS, headers={"etag": '"ours"'}))
    got = await fetch(ics_egress.url("/a.ics"), etag=None, settings=get_settings())
    assert got == Fetched(ICS, '"ours"')  # a redirect on the same host keeps it


async def test_a_fetch_names_the_product_and_its_version(ics_egress: IcsStub) -> None:
    """Module review M10a (nit): never the HTTP library and its version."""
    ics_egress.state.serve("/a.ics", Answer(body=ICS))
    await fetch(ics_egress.url("/a.ics"), etag=None, settings=get_settings())
    [sent] = ics_egress.state.requests("/a.ics")
    assert sent["user-agent"] == f"to-herd-cats-ai/{app_version()}"
