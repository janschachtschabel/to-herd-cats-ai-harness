"""The sent copy (plan M11 decision 15, Task 9c): after a send over SMTP, the mail is
appended to the folder the server marks `\\Sent` (RFC 6154), the one change of a
mailbox's state the system ever makes.

- Only a server offering `SPECIAL-USE` is asked, with `LIST (SPECIAL-USE) "" "*"`
  where it offers `LIST-EXTENDED` (RFC 5258), else a plain `LIST "" "*"` whose flags
  carry the special use (RFC 6154 section 2). The answer is read within
  `FOLDER_BYTES`, each literal at most `imap_lines.MAX_LINE`, by
  `imap_folders.special_use`: the first selectable folder marked `\\Sent`. A name alone
  (`Sent`, `Gesendet`) says nothing; none marked: no copy, `False`.
- `APPEND` names the folder as a literal of exactly the bytes the server listed (never
  quoted or re-encoded by us), with the flag `\\Seen` and the mail with CRLF line ends
  as the second literal; both synchronizing (`{n}`): each waits for the server's `+`.
  `imaplib` sends a literal it is given as a bound method, asked once per `+`
  (`_Literals.next`); a third `+` is `mail.protocol`.
- A server refusing the APPEND (NO, BAD) is `mail.sent_copy_failed`; its words are
  never read. Nothing is selected, stored or expunged.
"""

import imaplib

from app.modules.mail.provider import PROTOCOL, SENT_COPY_FAILED, MailFailed
from app.modules.mail.wire import imap_folders, imap_lines
from app.modules.mail.wire.imap_session import CHECK_BYTES, BoundedIMAP4

LINE_BYTES = imap_lines.MAX_LINE + 64  # one LIST line with its literal's announcement
FOLDER_BYTES = imap_folders.MAX_FOLDER_LINES * 2 * LINE_BYTES + CHECK_BYTES
APPEND_BYTES = CHECK_BYTES  # the continuations and the tagged answer


class _Literals:
    """The two literals of one APPEND, one for each `+` of the server."""

    def __init__(self, name: bytes, message: bytes) -> None:
        self._left = [name + b" (\\Seen) {%d}" % len(message), message]

    def next(self, continuation: bytes | None) -> bytes:
        if not self._left:
            raise MailFailed(PROTOCOL)
        return self._left.pop(0)


def sent_folder(client: BoundedIMAP4) -> bytes | None:
    """The `\\Sent` folder's name as the server wrote it, or None."""
    if "SPECIAL-USE" not in client.capabilities:
        return None
    args: tuple[str, ...] = ('""', '"*"')
    if "LIST-EXTENDED" in client.capabilities:
        args = ("(SPECIAL-USE)", *args)
    with client.bounded(FOLDER_BYTES, literal=imap_lines.MAX_LINE):
        typ, data = client._simple_command("LIST", *args)
        typ, data = client._untagged_response(typ, data, "LIST")
    if typ != "OK":
        raise MailFailed(PROTOCOL)
    name = imap_folders.special_use(data).sent
    return None if name is None else name.encode("utf-8")


def file_sent(client: BoundedIMAP4, message: bytes) -> bool:
    """`message` (CRLF line ends) appended to the `\\Sent` folder; False without one."""
    name = sent_folder(client)
    if name is None:
        return False
    client.literal = _Literals(name, message).next  # type: ignore[assignment]
    try:
        with client.bounded(APPEND_BYTES, literal=0):
            typ, _ = client._simple_command("APPEND", f"{{{len(name)}}}")
    except imaplib.IMAP4.abort:
        raise
    except imaplib.IMAP4.error:  # BAD: refused, whatever it says
        raise MailFailed(SENT_COPY_FAILED, part="imap") from None
    finally:
        client.literal = None
    if typ != "OK":
        raise MailFailed(SENT_COPY_FAILED, part="imap")
    return True
