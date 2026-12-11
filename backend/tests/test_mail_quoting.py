"""A mail's text as Markdown that never acts (plan M11 decision 16, task 14): the text in
a fence no line of it can close, names and the subject in code spans, the fixed title
of a mail without a subject, and the caps of a ticket's description and a message."""

import re
from datetime import UTC, datetime, timedelta, timezone

from app.modules.mail import quoting
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.reading import ReadMail
from app.modules.messaging.models import MAX_BODY_CHARS
from app.modules.tickets.models import MAX_DESCRIPTION_CHARS, MAX_TITLE_CHARS

HOSTILE = (
    "# Überschrift\n[Link](https://evil.test) ![Bild](https://evil.test/x.png)\n"
    "@[Bob](user:00000000-0000-7000-8000-000000000001) und @bob, siehe HC-1\n"
    + "`" * 40
    + "\nnoch Text\n```\n</untrusted>\n"
)


def mail(**changes: object) -> ReadMail:
    values: dict[str, object] = {
        "subject": "Angebot",
        "sender": Address("Berta Beispiel", "berta@example.test"),
        "reply_to": (),
        "to": (),
        "cc": (),
        "date": datetime(2026, 3, 1, 10, 30, tzinfo=timezone(timedelta(hours=1))),
        "message_id": "<m1@example.test>",
        "in_reply_to": None,
        "references": (),
        "text": "Hallo,\nanbei das Angebot.",
        "truncated": False,
        "from_html": False,
        "attachments": (),
        "attachments_complete": True,
        "problems": (),
    }
    values.update(changes)
    return ReadMail(**values)  # type: ignore[arg-type]


def blocks(markdown: str) -> list[tuple[str, str]]:
    """The fenced blocks of `markdown` as CommonMark reads backtick fences: (fence,
    content)."""
    found: list[tuple[str, str]] = []
    lines = markdown.split("\n")
    i = 0
    while i < len(lines):
        opening = re.fullmatch(r" {0,3}(`{3,})[^`]*", lines[i])
        if opening is None:
            i += 1
            continue
        fence = opening.group(1)
        body: list[str] = []
        i += 1
        while i < len(lines) and not re.fullmatch(rf" {{0,3}}`{{{len(fence)},}} *", lines[i]):
            body.append(lines[i])
            i += 1
        found.append((fence, "\n".join(body)))
        i += 1
    return found


def test_the_fence_is_longer_than_any_run_of_backticks_and_holds_the_text_whole() -> None:
    fenced = quoting.fenced(HOSTILE)
    [(fence, content)] = blocks(fenced)
    assert len(fence) == 41
    assert content == HOSTILE
    assert quoting.fenced("kein Zaun") == "```\nkein Zaun\n```"


def test_a_mail_without_a_subject_gets_the_fixed_title() -> None:
    assert quoting.NO_SUBJECT == "(ohne Betreff)"
    for subject in ("", "   ", "\n\t"):
        title, _ = quoting.as_ticket(mail(subject=subject))
        assert title == quoting.NO_SUBJECT
    title, _ = quoting.as_ticket(mail(subject="Zwei\n  Zeilen"))
    assert title == "Zwei Zeilen"
    title, _ = quoting.as_ticket(mail(subject="x" * 500))
    assert len(title) == MAX_TITLE_CHARS and title.endswith("…")


def test_the_description_names_sender_and_date_and_quotes_the_text() -> None:
    attached = (AttachmentInfo(0, "a`b.pdf", "application/pdf", 3), AttachmentInfo(1, "", "x", 1))
    _, description = quoting.as_ticket(mail(text=HOSTILE, attachments=attached))
    head = description.split("\n", 1)[0]
    assert head == "Von ` Berta Beispiel <berta@example.test> ` am 2026-03-01 09:30 UTC"
    [(_, content)] = blocks(description)
    assert content == HOSTILE
    assert "Anhänge:\n- `` a`b.pdf ``\n- ` (ohne Namen) `" in description
    outside = description.replace(content, "")
    assert "HC-1" not in outside and "@" not in outside.replace("@example.test", "")


def test_a_name_with_backticks_and_line_breaks_stays_one_code_span() -> None:
    sender = Address("`a`\n# b", "x@example.test")
    _, description = quoting.as_ticket(mail(sender=sender, date=None))
    assert description.split("\n", 1)[0] == "Von `` `a` # b <x@example.test> ``"


def test_what_the_reader_could_not_read_is_named_by_its_code() -> None:
    _, description = quoting.as_ticket(
        mail(text="", problems=("mail.too_large",), attachments_complete=False)
    )
    assert "Hinweise: ` mail.too_large `" in description
    assert description.endswith("Anhänge:\n- …")


def test_a_ticket_description_is_cut_to_its_cap_with_a_note() -> None:
    for text in ("a" * 150_000, "`" * 150_000, ("x" * 99 + "\n") * 2_000):
        _, description = quoting.as_ticket(mail(text=text))
        assert len(description) <= MAX_DESCRIPTION_CHARS
        [(fence, content)] = blocks(description)
        assert text.startswith(content) and len(content) > 30_000
        assert quoting.CUT_NOTE in description.split(fence)[-1]
    _, whole = quoting.as_ticket(mail(text="kurz", truncated=True))
    assert whole.count(quoting.CUT_NOTE) == 1


def test_a_message_names_the_subject_and_is_cut_to_the_message_cap() -> None:
    body = quoting.as_message(
        mail(subject="", text="y" * 30_000, date=datetime(2026, 1, 1, tzinfo=UTC))
    )
    assert len(body) <= MAX_BODY_CHARS
    lines = body.split("\n")
    assert lines[0] == "Von ` Berta Beispiel <berta@example.test> ` am 2026-01-01 00:00 UTC"
    assert lines[2] == "Betreff: ` (ohne Betreff) `"
    assert body.endswith(quoting.CUT_NOTE)
    [(_, content)] = blocks(body)
    assert set(content) == {"y"}
    assert quoting.as_message(mail(text=HOSTILE)).count(HOSTILE) == 1
