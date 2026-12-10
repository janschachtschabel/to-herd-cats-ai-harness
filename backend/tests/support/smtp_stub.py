"""An SMTP server for tests (plan M11 Task 9a; Task 9c adds MAIL, RCPT and DATA): TLS
for `imap.test`, `smtp.test` and `other.test` with the stub's own CA, from the first byte or after
STARTTLS (`mail_line_stub.py`). It knows EHLO, STARTTLS, AUTH PLAIN (with or without the
initial response) and QUIT; every line read is logged.

Modes besides the shared ones (`silent`, `endless_line`, `flood`): `no_starttls` (the
extension is withheld), `marker` (server text `MARKER` in the greeting and every
refusal), `no_plain` (AUTH offers LOGIN only), `auth_504` and `auth_454` (AUTH answered
so)."""

import base64
import binascii

from tests.support.mail_line_stub import MARKER, LineStub, Wire


class SmtpStub(LineStub):
    names = ("imap.test", "smtp.test", "other.test")

    def session(self, wire: Wire) -> None:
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
            elif word == b"QUIT":
                wire.send(b"221 bye\r\n")
                return
            else:
                wire.send(b"502 unknown" + said + b"\r\n")

    def _accepts(self, answer: bytes) -> bool:
        try:
            decoded = base64.b64decode(answer, validate=True)
        except binascii.Error:
            return False
        _, _, rest = decoded.partition(b"\0")
        user, _, password = rest.partition(b"\0")
        known = self.state.users.get(user.decode("utf-8", "replace"))
        return known is not None and known.encode() == password
