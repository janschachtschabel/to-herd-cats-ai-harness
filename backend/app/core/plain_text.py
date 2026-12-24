"""Cleaning text people type or files are named: one line, or paragraphs. Bidi controls
are dropped (they would reorder what stands beside them), other controls and line or
paragraph separators read as white space. Joiners, variation selectors and emoji stay."""

import re
import unicodedata

# Bidi controls (embeddings, overrides, isolates, marks).
BIDI_CONTROLS = frozenset(
    [chr(c) for c in range(0x202A, 0x202F)]
    + [chr(c) for c in range(0x2066, 0x206A)]
    + ["\u200e", "\u200f", "\u061c"]
)
# Line and paragraph separators, besides the C0/C1 controls: read as a space.
_BREAKS = frozenset({"\u2028", "\u2029"})
_LINE_ENDS = re.compile("\r\n|[\r\u0085\u2028\u2029]")
_MANY_BLANK_LINES = re.compile(r"\n{3,}")


def _kept(c: str) -> str:
    if c in BIDI_CONTROLS:
        return ""
    if c in _BREAKS or unicodedata.category(c) == "Cc":
        return " "
    return c


# Letters and symbols that show as nothing though they are neither spaces nor controls.
_BLANK_LETTERS = frozenset("\u115f\u1160\u2800\u3164\uffa0")


def shows(text: str) -> bool:
    """Whether a reader sees anything of it: more than spaces, joiners and blanks."""
    return any(unicodedata.category(c)[0] not in "CZM" and c not in _BLANK_LETTERS for c in text)


def one_line(raw: str) -> str:
    """NFC, no controls, white space folded; may be empty."""
    kept = "".join(_kept(c) for c in unicodedata.normalize("NFC", raw))
    return " ".join(kept.split())


def paragraphs(raw: str) -> str:
    """Plain text with its line breaks: NFC, no other controls, no white space at the end
    of a line, at most one blank line in a row, none around; may be empty."""
    text = _LINE_ENDS.sub("\n", unicodedata.normalize("NFC", raw))
    lines = ["".join(_kept(c) for c in line).rstrip() for line in text.split("\n")]
    return _MANY_BLANK_LINES.sub("\n\n", "\n".join(lines)).strip()
