"""`mime/parser.py` builds what `email.feedparser` builds from the same bytes in one
feed (review RC8-3/RC8-4): every message's header fields as stored, payload, preamble,
epilogue, default type, "From " line and defects, over the prepass's random mails
(`tests/test_mail_prepass.py`), also fed in pieces of a few bytes and handed on in
blocks of a few characters, so every piece and block border is crossed."""

import random
from email.feedparser import BytesFeedParser
from email.message import Message

import pytest

from app.modules.mail.mime import parser
from app.modules.mail.mime.raw import RAW
from tests.test_mail_prepass import CASES, SEED, _mail


def _stdlib(raw: bytes) -> Message:
    feed = BytesFeedParser(policy=RAW)
    feed.feed(raw)
    return feed.close()


def _dump(root: Message) -> list[object]:
    found: list[object] = []
    pending = [root]
    while pending:
        part = pending.pop()
        payload = part._payload  # type: ignore[attr-defined]  # noqa: SLF001
        found.append(
            (
                list(part.raw_items()),
                payload if isinstance(payload, str) else len(payload),
                part.preamble,
                part.epilogue,
                part.get_default_type(),
                part.get_unixfrom(),
                [type(defect).__name__ for defect in part.defects],
            )
        )
        if isinstance(payload, list):
            pending.extend(reversed(payload))
    return found


def _built(raw: bytes, build: object) -> list[object] | str:
    try:
        return _dump(build(raw))  # type: ignore[operator]
    except AssertionError:  # the parser's own assert (a line after a part)
        return "assert"


@pytest.mark.parametrize("feed", [parser.FEED_BYTES, 7, 2, 1])
def test_the_parser_builds_what_email_builds(feed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parser, "FEED_BYTES", feed)
    rng = random.Random(SEED + feed)
    cases = CASES if feed > 1 else CASES // 5
    for case in range(cases):
        raw = _mail(rng)
        assert _built(raw, parser.parse) == _built(raw, _stdlib), (case, raw)


@pytest.mark.parametrize(
    "raw",
    [
        b"Content-Type: multipart/mixed; boundary=a\r\n\r\n--a\r\n\r\n"
        + b"x\r\n" * 100_000
        + b"--a--\r\n",
        b"Content-Type: text/plain\n\n" + b"\xe4\r" * 50_000 + b"\r\n" * 3,
        b"Content-Type: multipart/mixed; boundary=a\n\n" + b"--ab\n" * 1_000 + b"--a\n\nx\n--a--\n",
        b"Content-Type: message/delivery-status\n\nA: 1\n\nB: 2\n" + b"\n" * 1_000,
    ],
)
def test_large_bodies_are_built_alike(raw: bytes) -> None:
    assert _dump(parser.parse(raw)) == _dump(_stdlib(raw))


def test_an_open_end_of_an_unknown_kind_holds_every_line() -> None:
    """A matcher `_starts_of` does not know is asked for every line."""
    assert parser._starts_of([lambda line: None]) == ("",)  # noqa: SLF001
