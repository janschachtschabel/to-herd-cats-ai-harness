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
