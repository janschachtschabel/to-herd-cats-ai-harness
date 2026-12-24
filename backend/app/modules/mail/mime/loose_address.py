"""Senders whose name breaks RFC 5322 because it is not quoted, as real programs write them
(audit AU8-3): `a@b.example <a@b.example>`, `Meier, Eva <a@b.example>`. Pure, for one piece
of a field (`address_chunks.py`) that `email`'s strict parser refused.

The strict parser guards against a name that passes for the address, so this takes the
address from one place only: the single `<addr-spec>` a piece ends in, itself a plain
address. Whatever stands before it is a name and is shown beside the address, also when
it holds an address. Stays refused: a second angle bracket, anything else in the
brackets, a name with quotes, comments or backslashes (where it ends is then a guess).
"""

import re

MAX_ADDRESS = 320
# Dot-atoms on both sides (RFC 5322 3.2.3; RFC 6532: other scripts too), no encoded word.
_ATOM = r"(?:[^\W_]|[!#$%&'*+/=?^_`{|}~-])+"
_ADDR_SPEC = re.compile(rf"{_ATOM}(?:\.{_ATOM})*@{_ATOM}(?:\.{_ATOM})*")
_UNCLEAR = re.compile(r'[<>()"\\]')


def split(piece: str) -> tuple[str, str] | None:
    """The name (its words not decoded yet) and the address, or None."""
    name, bracket, rest = piece.partition("<")
    address = rest.removesuffix(">")
    if not bracket or address == rest or len(address) > MAX_ADDRESS or "=?" in address:
        return None
    if _UNCLEAR.search(name) or _ADDR_SPEC.fullmatch(address) is None:
        return None
    return name.strip(), address


def is_name(piece: str) -> bool:
    """Whether a piece may be the first part of a name cut at its unquoted comma."""
    return "@" not in piece and _UNCLEAR.search(piece) is None
