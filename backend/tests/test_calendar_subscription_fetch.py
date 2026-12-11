"""Fetching a subscription's file (plan M10 task 8b, decision 11, M9): the guard, the
redirect loop, the size after unpacking, failures as codes."""

import gzip
import zlib

import pytest

from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.modules.calendars.subscription_fetch import (
    Fetched,
    FetchFailed,
    NotModified,
    fetch,
)
from app.modules.calendars.subscription_urls import host_of, normalise
from tests.support.ics_stub import Answer, IcsStub

ICS = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//t//t//EN\r\nEND:VCALENDAR\r\n"


async def _fetch(url: str, etag: str | None = None) -> Fetched | NotModified:
    return await fetch(url, etag=etag, settings=get_settings())


async def _code(url: str) -> str:
    with pytest.raises(FetchFailed) as failed:
        await _fetch(url)
    return failed.value.code


def test_webcal_addresses_become_https_and_userinfo_is_refused() -> None:
    settings = get_settings()
    assert normalise("webcal://Cal.Example.org/a.ics?k=1#x", settings) == (
        "https://cal.example.org/a.ics?k=1"
    )
    assert normalise("WEBCALS://cal.example.org:8443/x", settings) == (
        "https://cal.example.org:8443/x"
    )
    assert normalise("https://cal.example.org:443", settings) == "https://cal.example.org/"
    assert normalise("https://bücher.example/k.ics", settings) == (
        "https://xn--bcher-kva.example/k.ics"
    )
    cases = {
        "https://user:pw@cal.example.org/a.ics": "subscription.url_credentials",
        "webcal://user@cal.example.org/a.ics": "subscription.url_credentials",
        "http://cal.example.org/a.ics": "subscription.url_not_https",
        "ftp://cal.example.org/a.ics": "subscription.url_not_https",
        "https:///a.ics": "subscription.url_invalid",
        "https://cal.example.org/a b.ics": "subscription.url_invalid",
        "https://10.0.0.1/a.ics": "subscription.url_private",
        "https://169.254.169.254/latest": "subscription.url_private",
        "https://localhost/a.ics": "subscription.url_private",
        "https://[::1]/a.ics": "subscription.url_private",
        "https://cal.example.org/" + "a" * 2100: "subscription.url_invalid",
        "https://" + ".".join(["a" * 50] * 5) + "/x.ics": "subscription.url_invalid",  # 254
        "https://cal.example.org:0/a.ics": "subscription.url_invalid",
    }
    for raw, code in cases.items():
        with pytest.raises(ValidationFailed) as refused:
            normalise(raw, settings)
        assert refused.value.code == code, raw
    assert host_of("https://cal.example.org:8443/secret/path?token=abc") == "cal.example.org"
    longest = ".".join(["a" * 50] * 4 + ["b" * 49])  # 253 characters, DNS's limit
    assert host_of(normalise(f"https://{longest}/x.ics", settings)) == longest


def test_an_allowed_private_host_may_be_named(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "calendar_allowed_hosts", "10.0.0.0/8, intra.local")
    assert normalise("https://10.0.0.1/a.ics", settings) == "https://10.0.0.1/a.ics"
    with pytest.raises(ValidationFailed):
        normalise("https://169.254.169.254/", settings)  # never, whatever is listed


async def test_a_file_is_fetched_with_its_etag_and_not_again_when_unchanged(
    ics_egress: IcsStub,
) -> None:
    ics_egress.state.serve("/a.ics", Answer(body=ICS, headers={"etag": '"v1"'}))
    fetched = await _fetch(ics_egress.url("/a.ics"))
    assert fetched == Fetched(ICS, '"v1"')
    ics_egress.state.serve("/a.ics", Answer(status=304))
    assert await _fetch(ics_egress.url("/a.ics"), etag='"v1"') == NotModified()
    sent = ics_egress.state.requests("/a.ics")
    assert "if-none-match" not in sent[0] and sent[1]["if-none-match"] == '"v1"'
    assert sent[0]["accept-encoding"] == "gzip, deflate"


async def test_a_redirect_to_a_private_address_is_refused(ics_egress: IcsStub) -> None:
    for target in (
        ics_egress.url("/b.ics", host="other.test"),  # a name that resolves privately
        ics_egress.url("/b.ics", host="private.test"),
        "https://10.1.2.3/b.ics",
        "https://169.254.169.254/latest/meta-data",
    ):
        ics_egress.state.serve("/a.ics", Answer(status=302, headers={"location": target}))
        assert await _code(ics_egress.url("/a.ics")) == "subscription.blocked"
    ics_egress.state.serve("/b.ics", Answer(body=ICS))
    assert ics_egress.state.requests("/b.ics") == []  # nothing reached the target
    # The same stub under its listed name is reached.
    ics_egress.state.serve("/a.ics", Answer(status=301, headers={"location": "/b.ics"}))
    assert await _fetch(ics_egress.url("/a.ics")) == Fetched(ICS, None)


async def test_more_than_three_redirects_are_refused(ics_egress: IcsStub) -> None:
    for step in range(4):
        ics_egress.state.serve(
            f"/r{step}", Answer(status=307, headers={"location": f"/r{step + 1}"})
        )
    ics_egress.state.serve("/r4", Answer(body=ICS))
    assert await _code(ics_egress.url("/r0")) == "subscription.too_many_redirects"
    assert ics_egress.state.requests("/r4") == []
    ics_egress.state.serve("/r1", Answer(status=308, headers={"location": "/r4"}))
    assert await _fetch(ics_egress.url("/r0")) == Fetched(ICS, None)  # 2 redirects


async def test_a_redirect_to_plain_http_is_refused(ics_egress: IcsStub) -> None:
    for location in (
        ics_egress.url("/b.ics", scheme="http"),
        "ftp://ics.test/b.ics",
        "https://user:pw@ics.test/b.ics",
        "",
    ):
        ics_egress.state.serve("/a.ics", Answer(status=302, headers={"location": location}))
        assert await _code(ics_egress.url("/a.ics")) == "subscription.redirect_invalid"


async def test_an_oversized_answer_is_cut_off(
    ics_egress: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "calendar_import_max_bytes", 4096)
    big = ICS + b"X" * 5000
    ics_egress.state.serve("/plain", Answer(body=big))
    assert await _code(ics_egress.url("/plain")) == "subscription.too_large"
    bomb = b"\0" * 50_000_000  # 50 MB unpacked, about 50 KB packed
    for packed in ("gzip", "deflate"):
        ics_egress.state.serve("/bomb", Answer(body=bomb, packed=packed))
        assert await _code(ics_egress.url("/bomb")) == "subscription.too_large"
    small = ICS * 10
    ics_egress.state.serve("/small", Answer(body=small, packed="gzip"))
    assert await _fetch(ics_egress.url("/small")) == Fetched(small, None)
    assert len(gzip.compress(bomb)) < 4096 * 20 and len(zlib.compress(bomb)) < 4096 * 20


async def test_failures_are_codes_never_the_answers_text(ics_egress: IcsStub) -> None:
    assert await _code(ics_egress.url("/missing")) == "subscription.http_404"
    ics_egress.state.serve("/a.ics", Answer(status=500, body=b"internal secret page"))
    assert await _code(ics_egress.url("/a.ics")) == "subscription.http_500"
    ics_egress.state.serve(
        "/a.ics", Answer(body=b"\x1f\x8bjunk", headers={"content-encoding": "gzip"})
    )
    assert await _code(ics_egress.url("/a.ics")) == "subscription.encoding"
    ics_egress.state.serve("/a.ics", Answer(body=ICS, headers={"content-encoding": "br"}))
    assert await _code(ics_egress.url("/a.ics")) == "subscription.encoding"
    assert await _code("https://nowhere.test/a.ics") == "subscription.unreachable"


async def test_a_certificate_the_guard_does_not_trust_fails_as_tls(
    ics_stub: IcsStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core import egress
    from app.core.egress import Network
    from tests.factories_subscriptions import resolve_ics_names

    monkeypatch.setattr(egress, "_network", Network(resolver=resolve_ics_names))
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", "ics.test")
    ics_stub.state.serve("/a.ics", Answer(body=ICS))
    assert await _code(ics_stub.url("/a.ics")) == "subscription.tls"


async def test_a_hanging_host_ends_as_a_timeout(ics_egress: IcsStub) -> None:
    ics_egress.state.serve("/slow", Answer(hang=True))
    with pytest.raises(FetchFailed) as failed:
        await fetch(ics_egress.url("/slow"), etag=None, settings=get_settings(), total_seconds=0.3)
    assert failed.value.code == "subscription.timeout"
