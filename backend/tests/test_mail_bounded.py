"""Reading a mail in a child process under hard limits (plan M11 Task 8, decision 13):
`mime_bounded.read_bounded` gives what `reading.read` gives, over `mime.transport`
JSON; `attachment_bounded` has the child write one attachment into a new file under
a cap. A child beyond its CPU time or memory, or one whose answer does not read, is
`mail.too_costly` and nothing of it is kept; the child sees none of the process's
settings."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.modules.mail import mime_bounded
from app.modules.mail.mime import problems, reading, transport
from app.modules.mail.mime.parts import AttachmentInfo
from tests.support import mail_hostile

DATA = Path(__file__).parent / "data" / "mail"
SAMPLES = sorted(DATA.glob("*.eml"))
SETTINGS = SimpleNamespace(mail_max_bytes=25 * 1024 * 1024, mail_parse_cpu_seconds=10)


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: p.stem)
def test_transport_gives_back_what_it_was_given(path: Path) -> None:
    mail = reading.read(path.read_bytes())
    assert transport.loads(transport.dumps(mail)) == mail


@pytest.mark.parametrize(
    "answer",
    [
        b"",
        b"[]",
        b'{"subject": "x"}',
        transport.dumps(reading.read((DATA / "plain.eml").read_bytes())).replace(
            b'"problems":[]', b'"problems":["mail.made_up"]'
        ),
        transport.dumps(reading.read((DATA / "plain.eml").read_bytes())).replace(
            b'"truncated":false', b'"truncated":0'
        ),
        transport.dumps(reading.read((DATA / "plain.eml").read_bytes())).replace(b"+01:00", b""),
    ],
)
def test_transport_refuses_what_it_did_not_write(answer: bytes) -> None:
    with pytest.raises(transport.TransportError):
        transport.loads(answer)


def test_an_attachments_answer_is_its_info_or_a_known_code() -> None:
    info = AttachmentInfo(index=2, filename="a.pdf", mime="application/pdf", size=7)
    assert transport.load_attachment(transport.dump_attachment(info)) == info
    assert transport.load_attachment(transport.dump_refusal("mail.too_large")) == "mail.too_large"
    for answer in (b'{"refused": "anything"}', b'{"attachment": {"index": -1}}', b"{}"):
        with pytest.raises(transport.TransportError):
            transport.load_attachment(answer)


async def test_the_child_gives_what_read_gives() -> None:
    for path in SAMPLES:
        raw = path.read_bytes()
        assert await mime_bounded.read_bounded(raw, SETTINGS, complete=True) == reading.read(raw)
    cut = (DATA / "attachments.eml").read_bytes()[:900]
    got = await mime_bounded.read_bounded(cut, SETTINGS, complete=False)
    assert got == reading.read(cut, complete=False) and not got.attachments_complete


async def test_html_leaves_the_child_only_as_text() -> None:
    got = await mime_bounded.read_bounded(
        (DATA / "html_only.eml").read_bytes(), SETTINGS, complete=True
    )
    assert got.from_html and "<" not in got.text and "javascript" not in repr(got)
    assert "track.example" not in repr(got) and "hunter2" not in repr(got)


async def test_the_child_runs_under_its_limits_and_any_failure_is_a_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hostile = mail_hostile.SHAPES["html_bomb"](mail_hostile.SIZE)
    with pytest.raises(mime_bounded.MailTooCostly) as refused:  # out of memory
        await mime_bounded.read_bounded(
            hostile, SETTINGS, complete=True, memory_bytes=32 * 1024 * 1024
        )
    assert refused.value.code == problems.TOO_COSTLY
    monkeypatch.setattr(mime_bounded, "CHILD", "tests.support.mail_spinning_child")
    with pytest.raises(mime_bounded.MailTooCostly) as refused:  # past its CPU second
        await mime_bounded.read_bounded(
            b"x", SimpleNamespace(mail_max_bytes=1024, mail_parse_cpu_seconds=1), complete=True
        )
    assert refused.value.code == problems.TOO_COSTLY
    monkeypatch.setattr(mime_bounded, "CHILD", "json.tool")  # an answer it did not write
    with pytest.raises(mime_bounded.MailTooCostly):
        await mime_bounded.read_bounded(b"[1]", SETTINGS, complete=True)


def test_the_child_gets_no_setting_of_the_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HERD_SECRET_KEY", "x" * 40)
    assert set(mime_bounded._environment()) == {"PATH", "LC_ALL"}


async def test_an_attachment_is_written_by_the_child_into_a_file_under_a_cap(
    tmp_path: Path,
) -> None:
    raw_path = tmp_path / "mail.eml"
    raw_path.write_bytes((DATA / "attachments.eml").read_bytes())
    out = tmp_path / "out" / "0"
    out.parent.mkdir()
    info = await mime_bounded.attachment_bounded(raw_path, 0, out, SETTINGS)
    assert (info.filename, info.mime, info.size) == ("Vertrag Müller.pdf", "application/pdf", 309)
    assert out.read_bytes() == b"%PDF-1.4\n" + b"x" * 300
    assert out.stat().st_mode & 0o777 == 0o600

    small = SimpleNamespace(mail_max_bytes=100, mail_parse_cpu_seconds=10)
    raw_path.write_bytes((DATA / "attachments.eml").read_bytes()[:100])  # within the cap
    capped = tmp_path / "out" / "capped"
    with pytest.raises(mime_bounded.AttachmentMissing):  # the cut mail holds none
        await mime_bounded.attachment_bounded(raw_path, 0, capped, small)
    raw_path.write_bytes((DATA / "attachments.eml").read_bytes())
    with pytest.raises(mime_bounded.MailTooCostly) as refused:  # the mail beyond the cap
        await mime_bounded.attachment_bounded(raw_path, 0, capped, small)
    assert refused.value.code == problems.TOO_LARGE and not capped.exists()

    with pytest.raises(mime_bounded.AttachmentMissing):
        await mime_bounded.attachment_bounded(raw_path, 7, tmp_path / "out" / "7", SETTINGS)
    assert not (tmp_path / "out" / "7").exists()
    with pytest.raises(ValueError):  # never over a file that is there
        await mime_bounded.attachment_bounded(raw_path, 1, out, SETTINGS)
    assert out.read_bytes() == b"%PDF-1.4\n" + b"x" * 300


async def test_an_attachment_just_within_the_cap_is_written_whole(tmp_path: Path) -> None:
    raw = (
        b"Content-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\n"
        b"Content-Type: application/octet-stream\r\nContent-Disposition: attachment\r\n\r\n"
        + b"z" * 2000
        + b"\r\n--b--\r\n"
    )
    raw_path = tmp_path / "mail.eml"
    raw_path.write_bytes(raw)
    out = tmp_path / "part"
    cap = SimpleNamespace(mail_max_bytes=len(raw) + 10, mail_parse_cpu_seconds=10)
    info = await mime_bounded.attachment_bounded(raw_path, 0, out, cap)
    assert info.size == 2000 and out.read_bytes() == b"z" * 2000


def test_the_settings_have_their_defaults() -> None:
    settings = Settings()
    assert settings.mail_parse_cpu_seconds == 10
    assert settings.mail_max_bytes == 25 * 1024 * 1024
