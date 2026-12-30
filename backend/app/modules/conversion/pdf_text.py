"""A PDF's own text as Markdown (spec 2026-12-30), pure, with `pypdf` (BSD-3-Clause):
page by page, every line escaped, a word divided at a line's end joined again. No
layout, no table is told from other lines, and nothing is read from pictures: a page
that is only a picture leaves the text `truncated`, a file of such pages is empty
(`conversion.empty`). The add-on service `convert` (Docling) does those.

A file that opens with an empty password is read; any other protected one is
`Protected`. A page that cannot be read is left out, `truncated`. pypdf bounds what a
stream may unpack to (`pypdf.Configuration`); time and memory are the child's limits."""

import re
from typing import IO, TYPE_CHECKING, Any

from app.modules.conversion.document_text import Blocks, Protected, escaped, out_of_time
from app.modules.conversion.texts import Markdown

if TYPE_CHECKING:
    from pypdf import PageObject

_BLANK_LINE = re.compile(r"\n[ \t]*\n")
# "Grund-\nlage" is one word, "Vor-\nund Nachteile" is not.
_DIVIDED = re.compile(r"(?<=[^\W\d_])[-\u00ad]\n(?=[a-zäöüß])(?!(?:und|oder|bzw|sowie|and|or)\b)")


def from_pdf(file: IO[bytes]) -> Markdown:
    from pypdf import PasswordType, PdfReader

    reader = PdfReader(file, strict=False)
    if reader.is_encrypted and reader.decrypt("") is PasswordType.NOT_DECRYPTED:
        raise Protected
    blocks = Blocks()
    for number in range(len(reader.pages)):
        if blocks.full or out_of_time():
            blocks.truncated = True
            break
        try:
            page = reader.pages[number]
            text = page.extract_text()
        except Exception:  # whatever a broken page raises: the others are still read
            blocks.truncated = True
            continue
        if text.strip():
            for paragraph in _BLANK_LINE.split(_DIVIDED.sub("", text)):
                blocks.add(escaped(paragraph, "\n"))
        elif _shows_a_picture(page):
            blocks.truncated = True
    return blocks.markdown()


def _shows_a_picture(page: "PageObject") -> bool:
    """Whether the page draws an image, by its resources alone (nothing is decoded)."""
    try:
        resources: Any = page.get("/Resources", {})
        drawn: Any = resources.get_object().get("/XObject", {})
        named = drawn.get_object().values()
        return any(x.get_object().get("/Subtype") in ("/Image", "/Form") for x in named)
    except Exception:
        return False
