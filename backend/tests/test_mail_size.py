"""How large a mail may be (plan M11 Task 8, review R8-6, re-check RC8-3 and RC8-4):
lines alone are linear work, so the prepass caps the parser's work at `WORK_BASE` or
`WORK_PER_BYTE` of the mail's size, never its lines. Here: the parser spends no more
than the prepass counts; a body costs no Python call and no interpreted line per line
of it (`mime/parser.py` hands it on in blocks), so the largest mail the setting
admits fits the child's default CPU limit by counted calls and lines; and mails of
the largest size, of the shortest lines nested three deep, ASCII and not, are read and
their attachment written by the real child at its defaults (1 GiB of address space).

Calls and interpreted lines become seconds at `CALLS_PER_SECOND`, half of what was
measured without a profiler (3.0 to 4.4 million calls a CPU second on a 2.1 GHz Xeon):
the child's CPU limit is the bound, and a slower machine still fits. The work done in
C per byte (decoding, searching for the next boundary) is what the real child's runs
prove (at most 3.2 CPU seconds there for 30 MiB of CRLF-only lines)."""

import asyncio
import sys
from collections.abc import Callable
from pathlib import Path
from types import FrameType, SimpleNamespace

import pytest

from app.core.config_mail import MIB, MailSettings
from app.modules.mail import mime_bounded
from app.modules.mail.mime import prepass, reading
from tests.test_mail_hostile import _counted

CALLS_PER_SECOND = 2_000_000
DEFAULT_CPU_SECONDS = MailSettings.model_fields["mail_parse_cpu_seconds"].default
LARGEST = next(
    bound.le
    for bound in MailSettings.model_fields["mail_max_bytes"].metadata
    if hasattr(bound, "le")
)
CSV_LINE = b"2026-12-09,12.50,3\n"  # an ordinary export: short lines
SHORTEST = b"a,b,c,\n"  # the shortest lines the prepass lets through at the top (2/7 < 0.3)


def csv_mail(size: int, *, depth: int = 3, line: bytes = CSV_LINE) -> bytes:
    """A mail of `size` bytes (about) whose attachment is CSV, nested `depth` deep."""
    head = b"From: anna@example.org\nTo: ben@example.net\nSubject: Zahlen\n"
    opening = closing = b""
    for level in range(depth):
        opening += b"Content-Type: multipart/mixed; boundary=b%d\n\n--b%d\n" % (level, level)
        closing = b"\n--b%d--\n" % level + closing
    if depth:
        opening += b"Content-Type: text/plain\n\nHallo\n--b%d\n" % (depth - 1)
    attachment = b"Content-Type: text/csv\nContent-Disposition: attachment; filename=z.csv\n\n"
    rest = size - len(head) - len(opening) - len(attachment) - len(closing)
    return head + opening + attachment + line * (rest // len(line)) + closing


@pytest.mark.parametrize("depth", [0, 1, 3])
@pytest.mark.parametrize("line", [SHORTEST, CSV_LINE, b"x" * 76 + b"\r\n"])
def test_the_parser_spends_what_the_prepass_counts(depth: int, line: bytes) -> None:
    raw = csv_mail(MIB, depth=depth, line=line)
    _, calls = _counted(reading.parse, raw)
    assert calls <= prepass.measure(raw).work


def _traced(raw: bytes) -> int:
    """Python calls and interpreted lines `reading.read` spends on `raw`."""
    count = 0

    def note(frame: FrameType, event: str, arg: object) -> Callable[..., object]:
        nonlocal count
        count += 1
        return note

    sys.settrace(note)
    try:
        reading.read(raw)
    finally:
        sys.settrace(None)
    return count


@pytest.mark.parametrize("line", [b"x\n", b"\xe4\n", b"\n", b"\r\n", CSV_LINE])
def test_the_largest_mail_fits_the_child_s_cpu_limit_by_count(line: bytes) -> None:
    """RC8-3/RC8-4: 2-byte lines, three levels, ASCII and not; also empty lines."""
    budget = DEFAULT_CPU_SECONDS * CALLS_PER_SECOND
    cap = max(prepass.WORK_BASE, prepass.WORK_PER_BYTE * LARGEST)
    small, large = (_traced(csv_mail(n * MIB, depth=3, line=line)) for n in (1, 2))
    per_mib = large - small
    assert per_mib < 1_000  # a MiB of these lines holds up to a million of them
    at_largest = small + per_mib * (LARGEST // MIB - 1)
    assert cap + at_largest <= budget // 2


def test_the_largest_mail_is_at_most_thirty_mib() -> None:
    """RC8-4: 30 MiB of lines that are not ASCII are read in the child within its
    1 GiB (below); beyond, the margin is not proved."""
    assert LARGEST == 30 * MIB


@pytest.mark.parametrize("line", [CSV_LINE, b"x\n", b"\xe4\n"])
def test_the_largest_mail_is_read_and_its_attachment_written(tmp_path: Path, line: bytes) -> None:
    """R8-6, RC8-3, RC8-4: the largest mail, its attachment of short lines nested
    three deep (up to 15 million lines), read and written out by the real child at its
    defaults."""
    settings = MailSettings()
    raw = csv_mail(LARGEST - 1_000, line=line)
    (tmp_path / "mail.eml").write_bytes(raw)
    limits = SimpleNamespace(
        mail_max_bytes=LARGEST, mail_parse_cpu_seconds=settings.mail_parse_cpu_seconds
    )

    async def both() -> tuple[reading.ReadMail, int]:
        mail = await mime_bounded.read_bounded(raw, limits, complete=True)
        out = tmp_path / "z.csv"
        info = await mime_bounded.attachment_bounded(tmp_path / "mail.eml", 0, out, limits)
        assert out.stat().st_size == info.size
        return mail, info.size

    mail, size = asyncio.run(both())
    assert mail.problems == () and mail.text == "Hallo"
    assert [attachment.filename for attachment in mail.attachments] == ["z.csv"]
    assert size > LARGEST - 1_000 - 1_000
