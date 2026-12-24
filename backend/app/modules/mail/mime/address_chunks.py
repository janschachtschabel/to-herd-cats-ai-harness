"""An address field cut into one piece per address before `email` parses it (review
RC8-2). Pure, one linear pass.

`email._parseaddr` joins a group's addresses by copying the whole list once per
address, in C: a group of 100,000 characters cost seconds. So no field reaches it
whole: the pass splits a field at its top-level commas (outside quotes, comments and
angle brackets), drops a group's name (`name:`) and ends a piece at a group's end
(`;`), so a piece holds no group, and each piece is parsed alone. At most
`MAX_CHUNKS` pieces of at most `MAX_CHUNK` characters each; an empty piece (a
trailing comma, an empty group) is none.
"""

import re
from typing import NamedTuple

MAX_CHUNK = 1_000  # characters of one address with its name: a longer one is unread
MAX_CHUNKS = 500  # pieces read of one field (`headers.MAX_ADDRESSES`)
_MARK = re.compile(r'[\\"(),:;<>]')


class Chunks(NamedTuple):
    """A field's pieces; `oversized` when one is longer than `MAX_CHUNK` (the pieces
    end before it), `more` when pieces beyond `MAX_CHUNKS` were left out, `grouped` when
    the field up to there holds a group's marks (`:`, `;`)."""

    pieces: tuple[str, ...]
    oversized: bool
    more: bool
    grouped: bool = False


def chunks(value: str) -> Chunks:
    pieces: list[str] = []
    start = 0
    skip = -1  # a character a backslash escapes
    quoted = angled = grouped = False
    depth = 0  # comments nest

    def cut(end: int) -> bool:
        """Close the piece `value[start:end]`; False once no more are taken."""
        piece = value[start:end].strip()
        if not piece:
            return True
        if len(piece) > MAX_CHUNK or len(pieces) >= MAX_CHUNKS:
            return False
        pieces.append(piece)
        return True

    for match in _MARK.finditer(value):
        at = match.start()
        if at == skip:
            continue
        mark = match.group()
        if mark == "\\":
            if quoted or depth:
                skip = at + 1
        elif quoted:
            quoted = mark != '"'
        elif mark == "(":
            depth += 1
        elif mark == ")":
            depth = max(0, depth - 1)
        elif depth:
            continue
        elif mark == '"':
            quoted = True
        elif mark == "<":
            angled = True
        elif mark == ">":
            angled = False
        elif angled:
            continue
        elif mark == ":":  # a group's name is no address
            start = at + 1
            grouped = True
        elif not cut(at):  # "," or a group's ";"
            return _stopped(pieces, value[start:at], grouped)
        else:
            start = at + 1
            grouped = grouped or mark == ";"
    if not cut(len(value)):
        return _stopped(pieces, value[start:], grouped)
    return Chunks(tuple(pieces), False, False, grouped)


def _stopped(pieces: list[str], piece: str, grouped: bool) -> Chunks:
    oversized = len(piece.strip()) > MAX_CHUNK and len(pieces) < MAX_CHUNKS
    return Chunks(tuple(pieces), oversized, not oversized, grouped)
