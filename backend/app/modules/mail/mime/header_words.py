"""What a person typed into a subject or a name, written as RFC 2047 encoded words of
our own (review RC8-7). Pure.

`email`'s header parser decodes an encoded word it finds in a value it is given, so
typed text that looks like one (`=?utf-8?b?…?=`) went out as the text it stands for,
a NUL or an ESC included. Such text (`needs_words`) is written here, whole, as words
of its UTF-8 bytes (`b` encoding), so the wire decodes to exactly what was typed; the
caller stores the field as it is (`Message.set_raw`), and no parser reads it again.
Every word fits a line of 78 octets after `Subject: ` or a folding space.
"""

import base64

WORD_BYTES = 42  # UTF-8 bytes one word holds: 56 base64 characters, a word of 68


def needs_words(value: str) -> bool:
    """Whether `value` holds what a parser would read as the start of an encoded word."""
    return "=?" in value


def encoded_words(value: str) -> list[str]:
    """`value` as encoded words, split between characters (never inside one)."""
    words: list[str] = []
    chunk = b""
    for char in value:
        data = char.encode("utf-8")
        if len(chunk) + len(data) > WORD_BYTES:
            words.append(_word(chunk))
            chunk = b""
        chunk += data
    if chunk:
        words.append(_word(chunk))
    return words


def _word(data: bytes) -> str:
    return "=?utf-8?b?" + base64.b64encode(data).decode("ascii") + "?="


def folded(words: list[str]) -> str:
    """Words as one field's value, a word a line (the generator writes `\\r\\n`)."""
    return "\n ".join(words)


def address_list(people: list[tuple[str, str]]) -> str:
    """`(name, addr-spec)` pairs as an address list: a name that is not plain ASCII
    text in encoded words, any other quoted; an address a line."""
    entries: list[str] = []
    for name, spec in people:
        if not name:
            entries.append(spec)
        elif needs_words(name) or not name.isascii():
            entries.append(folded(encoded_words(name)) + "\n <" + spec + ">")
        else:
            quoted = name.replace("\\", "\\\\").replace('"', '\\"')
            entries.append(f'"{quoted}" <{spec}>')
    return ",\n ".join(entries)
