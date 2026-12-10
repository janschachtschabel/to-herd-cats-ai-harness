"""An IMAP server for tests (plan M11 Task 9a; Task 9b adds mailboxes and messages):
TLS for `imap.test`, `smtp.test` and `other.test` with the stub's own CA, from the first byte or
after STARTTLS (`mail_line_stub.py`). It knows CAPABILITY, STARTTLS, AUTHENTICATE
PLAIN, LOGIN (always refused, but logged), EXAMINE INBOX and LOGOUT; every line read is
logged, the AUTHENTICATE response line too.

Modes besides the shared ones (`silent`, `endless_line`, `flood`): `literal` (EXAMINE
answers with a literal of a gibibyte, announced and never sent), `no_starttls` (the
capability is withheld), `preauth` (the greeting says PREAUTH), `marker` (server text
`MARKER` in the greeting and every refusal), `no_plain` (AUTH=PLAIN is withheld),
`auth_bad` (AUTHENTICATE answered BAD), `auth_unavailable` (answered
`NO [UNAVAILABLE]`)."""

import base64
import binascii

from tests.support.mail_line_stub import MARKER, LineStub, Wire


class ImapStub(LineStub):
    names = ("imap.test", "smtp.test", "other.test")

    def _capabilities(self, secured: bool) -> bytes:
        words = [b"IMAP4rev1"] if "no_plain" in self.state.modes else [b"IMAP4rev1", b"AUTH=PLAIN"]
        if self.security == "starttls" and not secured and "no_starttls" not in self.state.modes:
            words.append(b"STARTTLS")
        return b"* CAPABILITY " + b" ".join(words) + b"\r\n"

    def session(self, wire: Wire) -> None:
        modes = self.state.modes
        said = f" {MARKER}".encode() if "marker" in modes else b""
        if "endless_line" in modes:
            wire.endless_line(b"* OK ")
            return
        if "preauth" in modes:
            wire.send(b"* PREAUTH ready" + said + b"\r\n")
        else:
            wire.send(b"* OK ready" + said + b"\r\n")
        if "flood" in modes:
            wire.flood()
            return
        secured = self.security == "tls"
        while (line := wire.line()) is not None:
            tag, _, rest = line.partition(b" ")
            command, _, argument = rest.partition(b" ")
            word = command.upper()
            if word == b"CAPABILITY":
                wire.send(self._capabilities(secured) + tag + b" OK done\r\n")
            elif word == b"STARTTLS" and self.security == "starttls" and not secured:
                if "no_starttls" in modes:
                    wire.send(tag + b" BAD unknown" + said + b"\r\n")
                    continue
                wire.send(tag + b" OK begin TLS\r\n")
                wire.upgrade()
                secured = True
            elif word == b"AUTHENTICATE" and "auth_bad" in modes:
                wire.send(tag + b" BAD no such mechanism" + said + b"\r\n")
            elif word == b"AUTHENTICATE" and argument.upper() == b"PLAIN":
                wire.send(b"+ \r\n")
                answer = wire.line()
                if answer is None:
                    return
                if "auth_unavailable" in modes:
                    wire.send(tag + b" NO [UNAVAILABLE] try later" + said + b"\r\n")
                elif self._accepts(answer):
                    wire.send(tag + b" OK signed in\r\n")
                else:
                    wire.send(tag + b" NO [AUTHENTICATIONFAILED] no" + said + b"\r\n")
            elif word == b"LOGIN":
                wire.send(tag + b" NO never" + said + b"\r\n")
            elif word == b"EXAMINE":
                if "literal" in modes:
                    wire.send(b"* 1 FETCH (BODY[] {1073741824}\r\n")
                    wire.hold()
                    return
                wire.send(
                    b"* 3 EXISTS\r\n* OK [UIDVALIDITY 7] ok\r\n"
                    + tag
                    + b" OK [READ-ONLY] EXAMINE done\r\n"
                )
            elif word == b"LOGOUT":
                wire.send(b"* BYE bye\r\n" + tag + b" OK done\r\n")
                return
            else:
                wire.send(tag + b" BAD unknown" + said + b"\r\n")

    def _accepts(self, answer: bytes) -> bool:
        try:
            decoded = base64.b64decode(answer, validate=True)
        except binascii.Error:
            return False
        _, _, rest = decoded.partition(b"\0")
        user, _, password = rest.partition(b"\0")
        known = self.state.users.get(user.decode("utf-8", "replace"))
        return known is not None and known.encode() == password
