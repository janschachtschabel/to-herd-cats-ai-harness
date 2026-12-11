"""An IMAP server for tests (plan M11 Task 9a; Task 9b adds the inbox,
`imap_stub_box.py`, with `UID SEARCH` and `UID FETCH`):
TLS for `imap.test`, `smtp.test` and `other.test` with the stub's own CA, from the first byte or
after STARTTLS (`mail_line_stub.py`). It knows CAPABILITY, STARTTLS, AUTHENTICATE
PLAIN, LOGIN (always refused, but logged), EXAMINE INBOX and LOGOUT; every line read is
logged, the AUTHENTICATE response line too.

Modes besides the shared ones (`silent`, `endless_line`, `flood`): `literal` (EXAMINE
answers with a literal of a gibibyte, announced and never sent), `no_starttls` (the
capability is withheld), `preauth` (the greeting says PREAUTH), `marker` (server text
`MARKER` in the greeting and every refusal), `no_plain` (AUTH=PLAIN is withheld),
`auth_bad` (AUTHENTICATE answered BAD), `auth_unavailable` (answered
`NO [UNAVAILABLE]`); Task 9b: `head_oversize` (a head's literal larger than the
partial asked for), `search_huge` (a SEARCH answer of more than a mebibyte),
`no_uidnext`, `fetch_no` (with `fetch_reply`: the FETCH answered NO);
`ImapState.fetch_reply` (raw FETCH lines sent in place of the answer), `auth_reply`
(the tagged answer to AUTHENTICATE), `box` (the inbox). Task 9c: `LIST` (plain, or
with the selection option `(SPECIAL-USE)`, answered from `ImapState.folders`, each
the bytes after `* LIST `) and `APPEND` with its folder name and its message as
literals (kept in `ImapState.appended`: folder, flags, message); modes
`no_special_use` (neither SPECIAL-USE nor LIST-EXTENDED offered), `no_list_extended`,
`append_no` (APPEND answered NO); review R9c-1: `special_use_signed_in` (SPECIAL-USE
and LIST-EXTENDED named only once a client signed in, as Dovecot and Gmail do). Every byte sent is counted (`StubState.sent`), a
literal read is logged as `LITERAL <bytes>`."""

import base64
import binascii
import re
from dataclasses import dataclass, field

from tests.support.imap_stub_box import Box, fetch_items, search, uid_set
from tests.support.mail_line_stub import MARKER, LineStub, StubState, Wire

_LITERAL_AT_END = re.compile(rb"\{([0-9]+)\}$")


FOLDERS = [b'(\\HasNoChildren) "/" INBOX', b'(\\HasNoChildren \\Sent) "/" "Sent"']
SPECIAL = (b"\\sent", b"\\drafts", b"\\junk", b"\\trash", b"\\archive", b"\\all", b"\\flagged")


@dataclass
class ImapState(StubState):
    box: Box = field(default_factory=Box)
    fetch_reply: bytes | None = None
    auth_reply: bytes | None = None
    folders: list[bytes] = field(default_factory=lambda: list(FOLDERS))
    appended: list[tuple[bytes, bytes, bytes]] = field(default_factory=list)

    def reset(self) -> None:
        super().reset()
        with self.lock:
            self.box = Box()
            self.fetch_reply = None
            self.auth_reply = None
            self.folders = list(FOLDERS)
            self.appended = []

    def commands(self) -> list[bytes]:
        """The commands read, without tags and literals."""
        return [
            line.split(b" ", 1)[1]
            for line in self.lines()
            if b" " in line and not line.startswith(b"LITERAL ")
        ]


class ImapStub(LineStub):
    names = ("imap.test", "smtp.test", "other.test")
    state: ImapState

    def __init__(self, security: str) -> None:
        super().__init__(security)
        self.state = ImapState()

    def _capabilities(self, secured: bool) -> bytes:
        modes = self.state.modes
        words = [b"IMAP4rev1"] if "no_plain" in modes else [b"IMAP4rev1", b"AUTH=PLAIN"]
        signed_in = any(b" AUTHENTICATE " in line for line in self.state.lines())
        hidden = "special_use_signed_in" in modes and not signed_in
        if "no_special_use" not in modes and not hidden:
            words += [b"SPECIAL-USE"] + ([] if "no_list_extended" in modes else [b"LIST-EXTENDED"])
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
                if self.state.auth_reply is not None:
                    wire.send(tag + b" " + self.state.auth_reply + b"\r\n")
                elif "auth_unavailable" in modes:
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
                box = self.state.box
                uidnext = box.uidnext or box.next_uid()
                next_line = (
                    b"" if "no_uidnext" in modes else b"* OK [UIDNEXT %d] next\r\n" % uidnext
                )
                wire.send(
                    b"* %d EXISTS\r\n* OK [UIDVALIDITY %d] ok\r\n" % (box.exists(), box.validity)
                    + next_line
                    + tag
                    + b" OK [READ-ONLY] EXAMINE done\r\n"
                )
            elif word == b"UID" and argument[:7].upper() == b"SEARCH ":
                if not self._search(wire, tag, argument[7:]):
                    return
            elif word == b"UID" and argument[:6].upper() == b"FETCH ":
                self._fetch(wire, tag, argument[6:])
            elif word == b"LIST":
                self._list(wire, tag, argument)
            elif word == b"APPEND":
                if not self._append(wire, tag, argument):
                    return
            elif word == b"LOGOUT":
                wire.send(b"* BYE bye\r\n" + tag + b" OK done\r\n")
                return
            else:
                wire.send(tag + b" BAD unknown" + said + b"\r\n")

    def _search(self, wire: Wire, tag: bytes, argument: bytes) -> bool:
        text = None
        literal = _LITERAL_AT_END.search(argument)
        if literal is not None:
            wire.send(b"+ go\r\n")
            text = wire.read_exact(int(literal.group(1)))
            if text is None or wire.line() is None:
                return False
            argument = argument[: literal.start()].rstrip()
        if "search_huge" in self.state.modes:
            found = b" ".join(b"%d" % uid for uid in range(1, 200_001))
        else:
            found = b" ".join(b"%d" % uid for uid in search(self.state.box, argument.split(), text))
        wire.send(b"* SEARCH" + (b" " + found if found else b"") + b"\r\n" + tag + b" OK done\r\n")
        return True

    def _fetch(self, wire: Wire, tag: bytes, argument: bytes) -> None:
        if self.state.fetch_reply is not None:
            done = b" NO no such message" if "fetch_no" in self.state.modes else b" OK done"
            wire.send(self.state.fetch_reply + tag + done + b"\r\n")
            return
        box = self.state.box
        which, _, items = argument.partition(b" ")
        uids: list[int] = []
        for low, high in uid_set(which, box.next_uid() - 1):
            uids += box.uids_within(low, high)
        for uid in sorted(set(uids)):
            mail = box.get(uid)
            assert mail is not None
            parts = fetch_items(uid, mail, items)
            line = b"* %d FETCH (" % uid
            texts = [part for part in parts if isinstance(part, bytes)]
            line += b" ".join(texts)
            bodies = [part for part in parts if isinstance(part, tuple)]
            if not bodies:
                wire.send(line + b")\r\n")
                continue
            name, data = bodies[0]
            if "head_oversize" in self.state.modes and b"HEADER" in name:
                data = data.ljust(20_000, b"x")
            line += (b" " if texts else b"") + name + b" {%d}\r\n" % len(data)
            wire.send(line + data + b")\r\n")
        wire.send(tag + b" OK done\r\n")

    def _list(self, wire: Wire, tag: bytes, argument: bytes) -> None:
        special = argument.upper().startswith(b"(SPECIAL-USE)")
        lines = [
            folder
            for folder in self.state.folders
            if not special or any(flag in folder.lower() for flag in SPECIAL)
        ]
        wire.send(b"".join(b"* LIST " + line + b"\r\n" for line in lines) + tag + b" OK done\r\n")

    def _append(self, wire: Wire, tag: bytes, argument: bytes) -> bool:
        """`APPEND {n}`, the name, ` (flags) {m}`, the message: two literals."""
        first = _LITERAL_AT_END.search(argument)
        if first is None:
            wire.send(tag + b" BAD literal expected\r\n")
            return True
        if "append_no" in self.state.modes:
            wire.send(tag + b" NO [TRYCREATE] no such folder\r\n")
            return True
        wire.send(b"+ go\r\n")
        name = wire.read_exact(int(first.group(1)))
        rest = wire.line()
        second = _LITERAL_AT_END.search(rest or b"")
        if name is None or rest is None or second is None:
            return False
        wire.send(b"+ go\r\n")
        message = wire.read_exact(int(second.group(1)))
        if message is None or wire.line() is None:
            return False
        with self.state.lock:
            self.state.appended.append((name, rest[: second.start()].strip(), message))
        wire.send(tag + b" OK [APPENDUID 7 1] done\r\n")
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
