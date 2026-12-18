"""How `read_mail` shows a mail (review R18-2, `agents/toolbox/mail_view.py`): a bounded
head, the full head on part 1 only, and parts that fit the loop's cut, so every
character of the text the run reads reaches the model in exactly one part."""

from datetime import UTC, datetime

from app.modules.agents.toolbox import mail_view
from app.modules.agents.toolbox.mail_view import MAX_CHARS, MAX_PARTS, OWN, parts_of
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.reading import ReadMail
from app.runtime.untrusted import MAX_TOOL_CHARS, frame_untrusted

REMOTE = "1-" + "9" * 30


def _mail(text: str, *, people: int = 1, files: int = 0, long: bool = False) -> ReadMail:
    name = "N" * (5_000 if long else 8)
    at = "a" * 60 if long else "a"
    to = tuple(Address(f"{name} {n}", f"p{n}{at}@example.test") for n in range(people))
    attachments = tuple(
        AttachmentInfo(n, ("datei-" * (300 if long else 1)) + f"{n}.pdf", "application/pdf", 10)
        for n in range(files)
    )
    return ReadMail(
        subject="S" * (10_000 if long else 20),
        sender=Address(name, f"fremd{at}@example.test"),
        reply_to=to,
        to=to,
        cc=to,
        date=datetime(2026, 3, 1, tzinfo=UTC),
        message_id="<" + "m" * 240 + "@x>",
        in_reply_to=None,
        references=(),
        text=text,
        truncated=False,
        from_html=False,
        attachments=attachments,
        attachments_complete=True,
        problems=("mail.charset_unknown",),
    )


def _body(part: str) -> str:
    return part.split("\n\n", 2)[2]  # OWN, the head, then the text


def _check_whole(mail: ReadMail) -> list[str]:
    parts = parts_of(mail, REMOTE)
    assert 1 <= len(parts) <= MAX_PARTS
    for part in parts:
        assert len(part) <= MAX_TOOL_CHARS
        assert "[… cut" not in frame_untrusted("mail", part)  # the frame cuts nothing
        assert part.startswith(OWN)
    assert "".join(_body(p) for p in parts) == mail.text[:MAX_CHARS]
    return parts


def test_a_short_mail_is_one_part_with_its_whole_head() -> None:
    [part] = _check_whole(_mail("Hallo\nWelt"))
    assert "part: 1 of 1" in part and "subject: " in part and "to: " in part


def test_many_recipients_and_attachments_are_counted_not_listed() -> None:
    mail = _mail("Text " * 3_000, people=60, files=45)
    parts = _check_whole(mail)
    first = parts[0]
    assert "+50 more" in first  # 60 addresses, 10 shown
    assert "+25 more" in first  # 45 attachments, 20 shown
    assert "p10a@example.test" not in first


def test_later_parts_carry_a_short_head_naming_the_mail() -> None:
    parts = _check_whole(_mail("Zeile\n" * 5_000, people=3, files=2))
    assert len(parts) > 2
    for n, part in enumerate(parts[1:], start=2):
        assert f"remote_id: {REMOTE}" in part and f"part: {n} of {len(parts)}" in part
        assert "to: " not in part and "attachments" not in part and "subject" not in part


def test_a_hostile_head_leaves_room_and_every_part_fits() -> None:
    """Names of 5,000 characters, a subject of 10,000, long attachment names, 50,000
    characters of text without a line break: still whole, within the parts allowed."""
    mail = _mail("x" * 60_000, people=500, files=100, long=True)
    parts = _check_whole(mail)
    assert mail_view.HEAD_CUT.strip() in parts[0]
    assert "the mail is longer than what can be read here" in parts[-1]


def test_the_parts_are_the_same_on_every_call() -> None:
    mail = _mail("Zeile mit Text\n" * 4_000, people=30)
    assert parts_of(mail, REMOTE) == parts_of(mail, REMOTE)
