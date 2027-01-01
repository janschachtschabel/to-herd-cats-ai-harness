"""A Markdown text as a Word file (spec 2027-01-01), pure. Nothing is fetched: an image
becomes its words, a link only ever an address the reader may press."""

from datetime import UTC, datetime
from html import escape
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from markdown_it import MarkdownIt

from app.modules.office.docx_blocks import MAX_COLUMNS, Blocks, TooManyColumns
from app.modules.office.docx_runs import Links, run
from app.modules.office.docx_styles import (
    CONTENT_TYPES,
    FOOTER,
    HEAD,
    ROOT_RELATIONS,
    SECTION,
    SETTINGS,
    Language,
    R,
    W,
    numbering,
    relations,
    styles,
)
from app.modules.office.signs import plain

MAX_CHARS = 100_000
MAX_NESTING = 40  # the parser leaves out what lies deeper: such a text is refused
_MARKDOWN = {"html": False, "linkify": False, "typographer": False, "maxNesting": MAX_NESTING}


class DocumentProblem(ValueError):
    """A document that cannot be made, in words for who wrote it."""


def docx(title: str, markdown: str, *, language: Language, now: datetime) -> bytes:
    """The file, its title above the text."""
    if len(markdown) > MAX_CHARS:
        raise DocumentProblem(f"A document holds at most {MAX_CHARS} characters.")
    tokens = MarkdownIt("js-default", _MARKDOWN).parse(markdown)
    if any(token.level >= MAX_NESTING - 1 and token.nesting == 1 for token in tokens):
        raise DocumentProblem("Lists and quotes are nested too deeply; flatten them.")
    title = " ".join(plain(title).split())
    if len(tokens) > 2 and tokens[0].tag == "h1" and _same(tokens[1].content, title):
        tokens = tokens[3:]  # the text begins with its title: once is enough
    links = Links()
    blocks = Blocks(links)
    try:
        blocks.add(tokens)
    except TooManyColumns:
        raise DocumentProblem(
            f"A table in a document has at most {MAX_COLUMNS} columns; use a spreadsheet."
        ) from None
    heading = f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr>{run(title)}</w:p>' if title else ""
    body = "".join(blocks.out)
    return _package(
        {
            "[Content_Types].xml": CONTENT_TYPES,
            "_rels/.rels": ROOT_RELATIONS,
            "docProps/core.xml": _properties(title, now),
            "word/document.xml": (
                f"{HEAD}<w:document {W} {R}><w:body>{heading}{body}{SECTION}</w:body></w:document>"
            ),
            "word/_rels/document.xml.rels": relations(links.relations()),
            "word/styles.xml": styles(language),
            "word/numbering.xml": numbering(blocks.starts),
            "word/settings.xml": SETTINGS,
            "word/footer1.xml": FOOTER,
        }
    )


def _same(heading: str, title: str) -> bool:
    return " ".join(heading.split()).casefold() == title.casefold()


def _properties(title: str, now: datetime) -> str:
    at = now.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        f'{HEAD}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/'
        'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(title, quote=False)}</dc:title><dc:creator>To Herd Cats</dc:creator>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{at}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{at}</dcterms:modified>'
        "</cp:coreProperties>"
    )


def _package(parts: dict[str, str]) -> bytes:
    file = BytesIO()
    with ZipFile(file, "w", ZIP_DEFLATED) as package:
        for name, content in parts.items():
            package.writestr(name, content)
    return file.getvalue()
