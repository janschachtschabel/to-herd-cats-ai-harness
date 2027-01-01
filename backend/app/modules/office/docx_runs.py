"""The words of a paragraph as Word's runs: emphasis, code, links, line breaks."""

import re
from collections.abc import Sequence
from xml.sax.saxutils import escape, quoteattr

from markdown_it.token import Token

from app.core.markdown_escape import clean
from app.modules.office.docx_styles import LINK_TYPE

_NO_XML = {0xFFFE: None, 0xFFFF: None}  # what XML 1.0 has no place for, `clean` aside
# Addresses a file may send its reader to; any other link keeps its words alone.
_ADDRESS = re.compile(r"(?:https?://|mailto:)[^\s]+", re.IGNORECASE)
_MARKS = {"strong": "<w:b/>", "em": "<w:i/>", "s": "<w:strike/>"}
MAX_ADDRESS = 2_000


def plain(text: str) -> str:
    return clean(text).translate(_NO_XML)


class Links:
    """The addresses a document links to, each once, as its relationships."""

    FIRST = 5  # after the document's own parts (`docx_styles.relations`)

    def __init__(self) -> None:
        self.ids: dict[str, str] = {}

    def of(self, address: str) -> str | None:
        address = plain(address)
        if len(address) > MAX_ADDRESS or not _ADDRESS.fullmatch(address):
            return None
        return self.ids.setdefault(address, f"rId{self.FIRST + len(self.ids)}")

    def relations(self) -> list[str]:
        return [
            f'<Relationship Id="{key}" Type="{LINK_TYPE}" Target={quoteattr(address)} '
            'TargetMode="External"/>'
            for address, key in self.ids.items()
        ]


def runs(tokens: Sequence[Token], links: Links, *, bold: bool = False) -> str:
    """Inline tokens of markdown-it as runs."""
    out: list[str] = []
    on = dict.fromkeys(_MARKS, 0)
    on["strong"] = int(bold)
    linked = False
    for token in tokens:
        mark, _, end = token.type.rpartition("_")
        if mark in on:
            on[mark] += 1 if end == "open" else -1
        elif token.type == "link_open":
            key = links.of(str(token.attrGet("href") or ""))
            linked = key is not None
            if key:
                out.append(f'<w:hyperlink r:id="{key}">')
        elif token.type == "link_close":
            out.append("</w:hyperlink>" if linked else "")
            linked = False
        elif token.type == "hardbreak":
            out.append("<w:r><w:br/></w:r>")
        else:
            look = "".join(sign for name, sign in _MARKS.items() if on[name])
            code = token.type == "code_inline"
            words = " " if token.type == "softbreak" else token.content  # an image: its words
            out.append(run(words, look, code=code, linked=linked))
    return "".join(out)


def run(words: str, look: str = "", *, code: bool = False, linked: bool = False) -> str:
    words = plain(words)
    if not words:
        return ""
    style = "Hyperlink" if linked else "Code" if code else ""
    named = f'<w:rStyle w:val="{style}"/>' if style else ""
    properties = f"<w:rPr>{named}{look}</w:rPr>" if named or look else ""
    lines = [
        f'<w:t xml:space="preserve">{escape(line)}</w:t>' if line else ""
        for line in words.expandtabs(4).split("\n")
    ]
    return f"<w:r>{properties}{'<w:br/>'.join(lines)}</w:r>"
