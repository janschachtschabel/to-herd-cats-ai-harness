"""An SMTP server for tests (plan M11 Task 9a; Task 9c adds MAIL, RCPT, DATA and RSET):
TLS for `imap.test`, `smtp.test` and `other.test` with the stub's own CA, from the first
byte or after STARTTLS (`mail_line_stub.py`). It knows EHLO, STARTTLS, AUTH PLAIN (with
or without the initial response) and QUIT; every line read is logged, a message's text
once as `MESSAGE <bytes>` (dot-stuffing undone), and each message accepted is kept
(`SmtpState.messages`: sender, recipients, text).

Modes besides the shared ones (`silent`, `endless_line`, `flood`): `no_starttls` (the
extension is withheld), `marker` (server text `MARKER` in the greeting and every
refusal), `no_plain` (AUTH offers LOGIN only), `auth_504` and `auth_454` (AUTH answered
so); Task 9c: `silent_after_data` (the end of the text is never answered),
`drop_after_data` (the connection closes once the text has come), `drop_in_data` (it
closes in the middle of the text), `silent_quit` (QUIT is never answered).
`SmtpState.refuse` names recipients answered 550; `SmtpState.replies` puts a reply in
place of the stub's own for a verb (`MAIL`, `RCPT`, `DATA`, `.` for the end of the
text)."""

import base64
import binascii
from dataclasses import dataclass, field

from tests.support.mail_line_stub import MARKER, LineStub, StubState, Wire


@dataclass
class SmtpState(StubState):
    refuse: set[str] = field(default_factory=set)
    replies: dict[bytes, bytes] = field(default_factory=dict)
    messages: list[tuple[str, list[str], bytes]] = field(default_factory=list)

    def reset(self) -> None:
        super().reset()
        with self.lock:
            self.refuse = set()
            self.replies = {}
            self.messages = []


def _bracketed(argument: bytes, word: bytes) -> str | None:
    """The address of `FROM:<a>` or `TO:<a>`."""
    if not argument.upper().startswith(word + b":<") or not argument.endswith(b">"):
        return None
    return argument[len(word) + 2 : -1].decode("ascii", "replace")


class SmtpStub(LineStub):
    names = ("imap.test", "smtp.test", "other.test")
    state: SmtpState

    def __init__(self, security: str) -> None:
        super().__init__(security)
        self.state = SmtpState()

    def session(self, wire: Wire) -> None:
        self._sender: str | None = None
        self._recipients: list[str] = []
        modes = self.state.modes
        said = f" {MARKER}".encode() if "marker" in modes else b""
        if "endless_line" in modes:
            wire.endless_line(b"220 ")
            return
        wire.send(b"220 smtp.test ESMTP" + said + b"\r\n")
        if "flood" in modes:
            wire.flood()
            return
        secured = self.security == "tls"
        while (line := wire.line()) is not None:
            word, _, argument = line.partition(b" ")
            word = word.upper()
            if word in (b"EHLO", b"HELO"):
                offers = [b"smtp.test"]
                if self.security == "starttls" and not secured and "no_starttls" not in modes:
                    offers.append(b"STARTTLS")
                offers.append(b"AUTH LOGIN" if "no_plain" in modes else b"AUTH PLAIN")
                reply = b"".join(b"250-" + o + b"\r\n" for o in offers[:-1])
                wire.send(reply + b"250 " + offers[-1] + b"\r\n")
            elif word == b"STARTTLS" and self.security == "starttls" and not secured:
                if "no_starttls" in modes:
                    wire.send(b"502 no" + said + b"\r\n")
                    continue
                wire.send(b"220 go ahead\r\n")
                wire.upgrade()
                secured = True
            elif word == b"AUTH":
                mechanism, _, initial = argument.partition(b" ")
                if mechanism.upper() != b"PLAIN" or "auth_504" in modes:
                    wire.send(b"504 no" + said + b"\r\n")
                    continue
                if "auth_454" in modes:
                    wire.send(b"454 4.7.0 try later" + said + b"\r\n")
                    continue
                if not initial:
                    wire.send(b"334 \r\n")
                    answer = wire.line()
                    if answer is None:
                        return
                    initial = answer
                if self._accepts(initial):
                    wire.send(b"235 ok\r\n")
                else:
                    wire.send(b"535 5.7.8 refused" + said + b"\r\n")
            elif word in (b"MAIL", b"RCPT", b"DATA", b"RSET"):
                if not self._transaction(wire, word, argument, said):
                    return
            elif word == b"QUIT":
                if "silent_quit" in modes:
                    wire.hold()
                    return
                wire.send(b"221 bye\r\n")
                return
            else:
                wire.send(b"502 unknown" + said + b"\r\n")

    def _transaction(self, wire: Wire, word: bytes, argument: bytes, said: bytes) -> bool:
        """One step of a mail; False when the connection is to end."""
        state = self.state
        if word == b"RSET":
            self._sender, self._recipients = None, []
            wire.send(b"250 reset\r\n")
            return True
        if word in state.replies:
            wire.send(state.replies[word] + said + b"\r\n")
            return True
        if word == b"MAIL":
            self._sender, self._recipients = _bracketed(argument, b"FROM"), []
            wire.send(b"250 ok\r\n" if self._sender else b"501 syntax" + said + b"\r\n")
            return True
        if word == b"RCPT":
            address = _bracketed(argument, b"TO")
            if address is None or address in state.refuse:
                wire.send(b"550 5.1.1 no such user" + said + b"\r\n")
            else:
                self._recipients.append(address)
                wire.send(b"250 ok\r\n")
            return True
        wire.send(b"354 go ahead\r\n")
        return self._text(wire, said)

    def _text(self, wire: Wire, said: bytes) -> bool:
        modes, state = self.state.modes, self.state
        lines: list[bytes] = []
        while True:
            line = wire.file.readline(1_000_000)
            if not line:
                return False
            if line == b".\r\n":
                break
            lines.append(line[1:] if line.startswith(b".") else line)
            if "drop_in_data" in modes and len(lines) == 3:
                return False
        text = b"".join(lines)
        with state.lock:
            state.log.append(b"MESSAGE " + text)
        if "drop_after_data" in modes:
            return False
        if "silent_after_data" in modes:
            wire.hold()
            return False
        if b"." in state.replies:
            wire.send(state.replies[b"."] + said + b"\r\n")
            return True
        with state.lock:
            state.messages.append((self._sender or "", list(self._recipients), text))
        wire.send(b"250 2.0.0 queued as 1\r\n")
        return True

    def _accepts(self, answer: bytes) -> bool:
        try:
            decoded = base64.b64decode(answer, validate=True)
        except binascii.Error:
            return False
        _, _, rest = decoded.partition(b"\0")
        user, _, password = rest.partition(b"\0")
        known = self.state.users.get(user.decode("utf-8", "replace"))
        return known is not None and known.encode() == password
