"""Audit 7, AU7-3: a mail whose text is more than its first plain part is shown short,
and nothing says so (`problems` empty, `truncated` False)."""

from app.modules.mail.mime.reading import read


def _mail(kind: str, *parts: str) -> bytes:
    head = "From: a@example.com\nSubject: S\nMIME-Version: 1.0\n"
    head += f'Content-Type: {kind}; boundary="b"\n\n'
    return (head + "".join(f"--b\n{part}\n" for part in parts) + "--b--\n").encode()


def test_text_after_an_inline_picture_is_not_lost_silently() -> None:
    """Apple Mail writes text, picture, text as three parts of multipart/mixed."""
    mail = read(
        _mail(
            "multipart/mixed",
            "Content-Type: text/plain\n\nBefore the picture.",
            "Content-Type: image/png\nContent-Disposition: inline; filename=p.png\n\nxx",
            "Content-Type: text/plain\n\nPlease cancel the order.",
        )
    )
    assert "Before the picture." in mail.text
    assert "Please cancel the order." in mail.text


def test_an_empty_plain_part_does_not_hide_the_html() -> None:
    mail = read(
        _mail(
            "multipart/alternative",
            "Content-Type: text/plain\n\n ",
            "Content-Type: text/html\n\n<p>The offer is attached.</p>",
        )
    )
    assert "The offer is attached." in mail.text


PNG = "Content-Type: image/png\nContent-Disposition: inline; filename=p.png\n\nxx"


def test_parts_are_joined_in_order_and_attachments_keep_their_numbers() -> None:
    mail = read(
        _mail(
            "multipart/mixed",
            PNG,
            "Content-Type: text/html\n\n<p>One</p>",
            "Content-Type: text/plain\nContent-Disposition: attachment\n\nnot shown",
            "Content-Type: text/plain\n\n \n",
            "Content-Type: text/plain\n\nTwo",
            PNG,
        )
    )
    assert mail.text == "One\n\nTwo"
    assert mail.from_html and not mail.truncated
    assert [(a.index, a.mime) for a in mail.attachments] == [
        (0, "image/png"),
        (1, "text/plain"),
        (2, "image/png"),
    ]


def test_of_alternatives_only_one_is_shown() -> None:
    """Apple Mail's rich text: the HTML version is a `multipart/mixed` of its own."""
    rich = (
        'Content-Type: multipart/mixed; boundary="c"\n\n'
        f"--c\nContent-Type: text/html\n\n<p>Rich one</p>\n--c\n{PNG}\n"
        "--c\nContent-Type: text/html\n\n<p>Rich two</p>\n--c--"
    )
    plain = read(_mail("multipart/alternative", "Content-Type: text/plain\n\nPlain", rich))
    assert (plain.text, plain.from_html) == ("Plain", False)
    blank = read(_mail("multipart/alternative", "Content-Type: text/plain\n\n", rich))
    assert (blank.text, blank.from_html) == ("Rich one\n\nRich two", True)


def test_the_text_limit_holds_for_all_parts_together() -> None:
    parts = ["Content-Type: text/plain\n\n" + "a" * 60] * 3
    mail = read(_mail("multipart/mixed", *parts), text_limit=100)
    assert mail.text == "a" * 60 + "\n\n" + "a" * 38
    assert mail.truncated


def test_html_parts_share_one_budget() -> None:
    part = "Content-Type: text/html\n\n" + "<b>x</b>" * 30_000  # 90,000 nodes
    mail = read(_mail("multipart/mixed", part, part, part))
    assert mail.truncated
    assert 60_000 <= mail.text.count("x") < 70_000
