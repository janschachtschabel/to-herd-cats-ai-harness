"""A PDF's own text as Markdown (spec 2026-12-30), pure, with `pypdf` (BSD-3-Clause):
page by page, every line escaped, a word divided at a line's end joined again. No
layout, no table is told from other lines, and nothing is read from pictures: a page
that is only a picture, or a scan with a stamp, leaves the text `truncated`, a file of
such pages is empty (`conversion.empty`). What was filled into a form follows the
pages. The add-on service `convert` (Docling) does those.

A file that opens with an empty password is read; any other protected one is
`Protected`. A page that cannot be read is left out, `truncated`. pypdf bounds what a
stream may unpack to (`pypdf.Configuration`); time and memory are the child's limits."""

import re
import unicodedata
from typing import IO, TYPE_CHECKING, Any

from app.modules.conversion.document_text import Blocks, Protected, escaped, out_of_time
from app.modules.conversion.texts import Markdown

if TYPE_CHECKING:
    from pypdf import PageObject, PdfReader

_BLANK_LINE = re.compile(r"\n[ \t]*\n")
# "Grund-\nlage" is one word, "Vor-\nund Nachteile" is not.
_DIVIDED = re.compile(r"(?<=[^\W\d_])[-\u00ad]\n(?=[a-zäöüß])(?!(?:und|oder|bzw|sowie|and|or)\b)")

# One sign for several letters (ﬃ), and Arabic letters by their form: no search finds a
# word with them.
_FORMS = re.compile("[\ufb00-\ufb06\ufb50-\ufdff\ufe70-\ufefc]+")
_NO_LETTERS = re.compile("[\ue000-\uf8ff]+")  # a font's own signs, unknown outside it
_LITTLE = 200  # characters: a page with fewer under a scan's picture is one with a stamp
_SCAN_PIXELS = 400_000  # A4 at 65 dots an inch: nobody scans coarser
_MOST_FIELDS = 5_000
_PASSWORD = 1 << 13  # a text field's flag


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
            text = _letters(page.extract_text())
        except Exception:  # whatever a broken page raises: the others are still read
            blocks.truncated = True
            continue
        if text.strip():
            for paragraph in _BLANK_LINE.split(_DIVIDED.sub("", text)):
                blocks.add(escaped(paragraph, "\n"))
            if len(text) < _LITTLE and _is_a_scan(page):
                blocks.truncated = True
        elif _shows_a_picture(page):
            blocks.truncated = True
    _fields(reader, blocks)
    return blocks.markdown()


def _letters(text: str) -> str:
    text = _FORMS.sub(lambda found: unicodedata.normalize("NFKC", found.group()), text)
    return _NO_LETTERS.sub(" ", text)


def _fields(reader: "PdfReader", blocks: Blocks) -> None:
    """What was filled into the file's form: `extract_text` reads the pages alone."""
    try:
        fields = reader.get_fields() or {}
        for place, (name, field) in enumerate(fields.items()):
            if place >= _MOST_FIELDS or blocks.full:
                blocks.truncated = True
                return
            if value := _filled_in(field):
                label = str(field.get("/TU") or name)
                blocks.paragraph(f"{label}: {value}")
    except Exception:  # a broken form: the pages stand
        blocks.truncated = True


def _filled_in(field: Any) -> str:
    kind, value, flags = field.get("/FT"), field.get("/V"), field.get("/Ff", 0)
    if kind == "/Btn":
        return "☒" if value not in (None, "", "/Off") else ""
    if kind not in ("/Tx", "/Ch") or value is None or (kind == "/Tx" and flags & _PASSWORD):
        return ""
    values = value if isinstance(value, list) else [value]
    return ", ".join(str(one) for one in values if isinstance(one, str))


def _is_a_scan(page: "PageObject") -> bool:
    """Whether one picture has roughly the shape of the page, as a scan has."""
    try:
        shape = float(page.mediabox.width) / float(page.mediabox.height)
        for picture in _drawn(page):
            width, height = int(picture.get("/Width", 0)), int(picture.get("/Height", 1))
            if width * height >= _SCAN_PIXELS and abs(width / height / shape - 1) < 0.2:
                return True
    except Exception:
        return False
    return False


def _shows_a_picture(page: "PageObject") -> bool:
    """Whether the page draws an image, by its resources alone (nothing is decoded)."""
    try:
        return any(x.get("/Subtype") in ("/Image", "/Form") for x in _drawn(page))
    except Exception:
        return False


def _drawn(page: "PageObject") -> list[Any]:
    resources: Any = page.get("/Resources", {})
    drawn: Any = resources.get_object().get("/XObject", {})
    return [x.get_object() for x in drawn.get_object().values()]
