"""Text that leaves a mail (plan M11 decision 12): no NUL, no C0 or C1 control
characters but line feed and tab, U+2028/2029 as line breaks; in a header (sender,
subject, names, file names) also no line breaks and no bidi controls; never a lone
surrogate (a JSON answer or PostgreSQL would refuse it; review R8-7), U+FFFD in its
place. And bytes read by a charset only through a codec that is safe to run on a
stranger's bytes. Pure."""

import codecs

_C0_C1 = [*range(0x00, 0x09), 0x0B, 0x0C, *range(0x0E, 0x20), *range(0x7F, 0xA0)]
_BIDI = [0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)]

_SURROGATES: dict[int, str | None] = dict.fromkeys(range(0xD800, 0xE000), "\ufffd")

_BODY: dict[int, str | None] = {**_SURROGATES, **dict.fromkeys(_C0_C1)}
_BODY.update({0x0D: "\n", 0x2028: "\n", 0x2029: "\n"})
_HEADER: dict[int, str | None] = {**_SURROGATES, **dict.fromkeys([*_C0_C1, *_BIDI])}
_HEADER.update({0x09: " ", 0x0A: " ", 0x0D: " ", 0x2028: " ", 0x2029: " "})

# Codecs that are text encodings but run in Python over their whole input
# (`punycode` in quadratic time), turn text into code points by escapes, or yield
# lone surrogates (`utf_7`). Compared by the codec's name with `_` for `-`
# (`codecs.lookup` names `unicode-escape`, `utf-7`).
_REFUSED_CODECS = frozenset(
    {"punycode", "idna", "raw_unicode_escape", "unicode_escape", "undefined", "utf_7"}
)
MAX_CHARSET = 40
# Labels browsers read as windows-1252 (WHATWG Encoding, 4.2): mails so labelled often
# hold its euro sign, quotes and dashes where ISO 8859-1 has control characters, which
# `clean` would drop without a word (audit AU8-4). Its five gaps become U+FFFD.
_WINDOWS_1252 = frozenset({"iso8859-1", "ascii"})


def clean(value: str, *, header: bool) -> str:
    """`value` without what must never leave (decision 12)."""
    if header:
        return value.translate(_HEADER).strip()
    return value.replace("\r\n", "\n").translate(_BODY)


def codec(charset: str | None) -> str | None:
    """The codec a declared charset names, if it is one we run (else None)."""
    if not charset:
        return "ascii"
    name = charset.strip().strip("\"'").lower()
    if not name or len(name) > MAX_CHARSET:
        return None
    try:
        info = codecs.lookup(name)
    except (LookupError, ValueError):
        return None
    refused = info.name.replace("-", "_") in _REFUSED_CODECS
    if refused or not getattr(info, "_is_text_encoding", True):
        return None
    return info.name


def _is_utf_8(data: bytes) -> bool:
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def decode(data: bytes, charset: str | None) -> tuple[str, bool]:
    """`data` as text by `charset` (none declared: UTF-8; ISO 8859-1: windows-1252;
    US-ASCII, which has no 8-bit bytes: UTF-8 where they read so, else windows-1252;
    unknown or refused: UTF-8 with replacement characters, and False)."""
    name = codec(charset)
    if name is None:
        return data.decode("utf-8", "replace"), False
    if not charset:  # undeclared: 8-bit bytes are most often UTF-8
        name = "utf-8"
    elif name in _WINDOWS_1252:
        name = "utf-8" if name == "ascii" and _is_utf_8(data) else "cp1252"
    try:
        return data.decode(name, "replace"), True
    except Exception:  # noqa: BLE001 (a codec's own failure on a stranger's bytes)
        return data.decode("utf-8", "replace"), False


def unescape(value: str) -> str:
    """A header value as `email` keeps it (8-bit bytes as surrogates) in readable
    text: the bytes as UTF-8, replacement characters where they are not."""
    try:
        return value.encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    except UnicodeEncodeError:
        return value.encode("utf-8", "replace").decode("utf-8", "replace")
