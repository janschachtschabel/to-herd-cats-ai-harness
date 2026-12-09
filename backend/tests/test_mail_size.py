"""How large a mail may be (plan M11 Task 8, review R8-6): lines alone are linear work,
so the prepass caps the parser's work at `WORK_BASE` or `WORK_PER_BYTE` of the mail's
size, never its lines. Here: the parser spends what the prepass counts, the largest
mail the setting admits fits the child's default CPU limit by counted calls, and a
25 MiB mail of short CSV lines is read and its attachment written by the real child.

Calls become seconds at `CALLS_PER_SECOND`, half of what was measured without a
profiler for these shapes (3.0 to 4.4 million calls a CPU second on a 2.1 GHz Xeon,
the prepass's own loop, which makes no calls, included): the child's CPU limit is the
bound, and a slower machine still fits."""

import asyncio
from pathlib import Path
from types import SimpleNamespace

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
    assert calls <= prepass.measure(raw).work + 1_000


def test_the_largest_mail_fits_the_child_s_cpu_limit_by_count() -> None:
    budget = DEFAULT_CPU_SECONDS * CALLS_PER_SECOND
    assert max(prepass.WORK_BASE, prepass.WORK_PER_BYTE * LARGEST) <= budget
    for depth, line in ((3, CSV_LINE), (0, SHORTEST)):
        small, large = (
            _counted(reading.read, csv_mail(n * MIB, depth=depth, line=line))[1] for n in (1, 2)
        )
        per_mib = large - small
        assert abs(small - per_mib) < per_mib // 100  # linear: no cost beyond the lines
        assert per_mib * LARGEST // MIB <= budget


def test_the_largest_mail_is_at_most_fifty_mib() -> None:
    """At 100 MiB the prepass would let through 31 million calls, and a mail of short
    lines holds about 1 GiB in the child (the address-space limit): R8-6 lowered the
    bound further."""
    assert LARGEST == 50 * MIB


def test_a_25_mib_csv_attachment_is_read_and_written(tmp_path: Path) -> None:
    """R8-6: about 1.4 million lines of CSV, nested three deep (more lines than the
    600,000 of the ruling), read and written out by the real child at its defaults."""
    settings = MailSettings()
    raw = csv_mail(settings.mail_max_bytes - 1_000)
    (tmp_path / "mail.eml").write_bytes(raw)
    limits = SimpleNamespace(
        mail_max_bytes=settings.mail_max_bytes,
        mail_parse_cpu_seconds=settings.mail_parse_cpu_seconds,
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
    assert size > 25 * MIB - 1_000 - 1_000
