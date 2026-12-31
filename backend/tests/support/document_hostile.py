"""Hostile PDF and Office files (spec 2026-12-30): each shape aims at one place where
reading could do more work than its bytes, recurse, or keep more than a page holds.
`SHAPES` maps a name to its MIME type and a builder that unpacks to about `size` bytes."""

import zlib
from collections.abc import Callable

from tests.support import documents

_OFFICE = "application/vnd.openxmlformats-officedocument."
PDF = "application/pdf"
WORD = f"{_OFFICE}wordprocessingml.document"
EXCEL = f"{_OFFICE}spreadsheetml.sheet"
POWERPOINT = f"{_OFFICE}presentationml.presentation"


def _fill(unit: str, size: int) -> str:
    return unit * max(1, size // len(unit))


def _sheet(rows: str, strings: tuple[str, ...] = ()) -> bytes:
    return documents.xlsx([("Blatt", "visible", rows)], strings=strings)


def docx_empty_paragraphs(size: int) -> bytes:
    return documents.docx(_fill("<w:p/>", size))


def docx_one_text(size: int) -> bytes:
    return documents.docx(documents.para(_fill("wort ", size)))


def docx_marks(size: int) -> bytes:
    return documents.docx(f"<w:p>{_fill(documents.run('*', '<w:b/>'), size)}</w:p>")


def docx_nested(size: int) -> bytes:
    table = "<w:tbl><w:tr><w:tc>" * 90 + "<w:p/>" + "</w:tc></w:tr></w:tbl>" * 90
    return documents.docx(_fill(table, size))


def docx_unclosed(size: int) -> bytes:
    return documents.docx(_fill("<w:tbl>", size))


def docx_wide_table(size: int) -> bytes:
    cell = "<w:tc><w:p><w:r><w:t>a</w:t></w:r></w:p></w:tc>"
    return documents.docx(f"<w:tbl><w:tr>{_fill(cell, size)}</w:tr></w:tbl>")


def docx_attributes(size: int) -> bytes:
    names = " ".join(f'a{n}="{n}"' for n in range(max(1, size // 14)))
    return documents.docx(f"<w:p {names}/>")


def docx_styles(size: int) -> bytes:
    styles = "".join(
        f'<w:style w:styleId="s{n}"><w:basedOn w:val="s{n + 1}"/></w:style>'
        for n in range(max(1, size // 65))
    )
    body = "".join(documents.para("a", '<w:pStyle w:val="s0"/>') for _ in range(2000))
    return documents.docx(body, styles=styles)


def xlsx_empty_cells(size: int) -> bytes:
    return _sheet(f"<row>{_fill('<c/>', size)}</row>")


def xlsx_empty_rows(size: int) -> bytes:
    return _sheet(_fill("<row/>", size))


def xlsx_far_cells(size: int) -> bytes:
    row = '<row r="1048576">' + documents.cell("XFD1048576", "1") + "</row>"
    return _sheet(_fill(row, size))


def xlsx_strings(size: int) -> bytes:
    return _sheet("<row/>", tuple("ab" for _ in range(max(1, size // 20))))


def xlsx_one_string_often(size: int) -> bytes:
    cell = documents.cell("A1", "0", kind="s")
    return _sheet(_fill(f"<row>{cell}</row>", size), ("wort " * 200_000,))


def xlsx_long_number(size: int) -> bytes:
    return _sheet(f"<row>{documents.cell('A1', '9' * size)}</row>")


def _pdf(objects: list[bytes]) -> bytes:
    """Objects 1, 2, …: the catalogue is the first."""
    made = bytearray(b"%PDF-1.7\n")
    places = []
    for number, content in enumerate(objects, 1):
        places.append(len(made))
        made += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    start = len(made)
    made += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    made += b"".join(b"%010d 00000 n \n" % place for place in places)
    made += b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(objects) + 1, start)
    return bytes(made)


_FONT = b"/Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>"
_ROOT = b"<</Type/Catalog/Pages 2 0 R>>"


def _stream(data: bytes, extra: bytes = b"") -> bytes:
    packed = zlib.compress(data)
    head = b"<</Length %d/Filter/FlateDecode%s>>stream\n" % (len(packed), extra)
    return head + packed + b"\nendstream"


def _page(content: bytes, resources: bytes = _FONT, *more: bytes) -> bytes:
    page = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Contents 4 0 R/Resources<<%s>>>>"
    pages = b"<</Type/Pages/Count 1/Kids[3 0 R]>>"
    return _pdf([_ROOT, pages, page % resources, _stream(content), *more])


def pdf_many_texts(size: int) -> bytes:
    return _page(b"BT /F 9 Tf " + b"(a)Tj 1 0 Td " * (size // 13) + b"ET")


def pdf_one_text(size: int) -> bytes:
    return _page(b"BT /F 9 Tf (" + b"wort " * (size // 5) + b")Tj ET")


def pdf_open_array(size: int) -> bytes:
    return _page(b"BT /F 9 Tf " + b"[" * size)


def pdf_calls_itself(size: int) -> bytes:
    form = _stream(
        b"/X Do /X Do " * 20, b"/Type/XObject/Subtype/Form/Resources<</XObject<</X 5 0 R>>>>"
    )
    return _page(b"/X Do", b"/XObject<</X 5 0 R>>", form)


def pdf_zip_bomb(size: int) -> bytes:
    inner = zlib.compress(b" " * (size * 40))
    page = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Contents 4 0 R/Resources<<%s>>>>" % _FONT
    packed = zlib.compress(inner)
    twice = b"<</Length %d/Filter[/FlateDecode/FlateDecode]>>stream\n%s\nendstream"
    pages = b"<</Type/Pages/Count 1/Kids[3 0 R]>>"
    return _pdf([_ROOT, pages, page, twice % (len(packed), packed)])


def pdf_pages_in_a_circle(size: int) -> bytes:
    return _pdf([_ROOT, b"<</Type/Pages/Count 9/Kids[2 0 R 2 0 R]>>"])


def pdf_one_page_often(size: int) -> bytes:
    kids = b"3 0 R " * (size // 6)
    pages = b"<</Type/Pages/Count %d/Kids[%s]>>" % (size // 6, kids)
    page = b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 9 9]/Contents 4 0 R/Resources<<%s>>>>" % _FONT
    return _pdf([_ROOT, pages, page, _stream(b"BT /F 9 Tf (a)Tj ET")])


def pdf_no_table(size: int) -> bytes:
    """Nothing says where the objects are: a reader looks for them itself."""
    return b"%PDF-1.7\n" + b"1 0 obj\n<<>>\nendobj\n" * (size // 21) + b"%%EOF"


def pptx_many_slides(size: int) -> bytes:
    shape = documents.shape([("a", 0)])
    count = min(2000, max(1, size // 1000))
    return documents.pptx([shape] * count)


def pptx_one_slide(size: int) -> bytes:
    return documents.pptx([_fill(documents.shape([("a", 0)]), size)])


SHAPES: dict[str, tuple[str, Callable[[int], bytes]]] = {
    name: (
        {"docx": WORD, "xlsx": EXCEL, "pptx": POWERPOINT, "pdf": PDF}[name.split("_")[0]],
        build,
    )
    for name, build in list(globals().items())
    if name.split("_")[0] in {"docx", "xlsx", "pptx", "pdf"} and callable(build)
}
