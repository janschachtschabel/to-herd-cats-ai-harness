"""Sample files for the role `convert` (plan M5 rest, task 8), made here so that none
comes from outside: a PDF with text and a ruled table, the same pages scanned (pictures
only), one of them with a stamp in its text layer, a PDF of both kinds, one with
JavaScript, one of 10,000 pages, a DOCX, an XLSX and a PPTX, all with German text.

    <docling's python> scripts/convert_samples.py DIR [PAGES]

runs in Docling's environment (`backend/convert`: python-docx, openpyxl, python-pptx,
pypdfium2 and Pillow are there), never in the app's. `EXPECTED` is what a conversion of
each must hold (`lang.pdf` must be refused); `scripts/convert_check.py` reads it."""

import ctypes
import io
import sys
from pathlib import Path

TITLE = "Prüfbericht über die Größe der Räume"
SENTENCE = "Die Tür im Flur schließt nicht, der Fußboden wölbt sich, und es zieht spürbar."
HEAD = ("Raum", "Fläche", "Höhe")
ROWS = (("Küche", "14,5", "2,60"), ("Büro", "22,0", "2,75"), ("Flur", "8,3", "2,55"))
STAMP = "Eingang 12.03.2026 Poststelle"  # the text layer of `stempel.pdf`, all of it
EXPECTED: dict[str, tuple[str, ...]] = {
    "bericht.pdf": ("Prüfbericht", "schließt", "wölbt", "Küche", "14,5", "2,75"),
    "scan.pdf": ("Prüfbericht", "schließt", "Fußboden", "Küche", "Büro"),
    "stempel.pdf": (*STAMP.split(), "Prüfbericht", "schließt", "Küche", "Büro"),
    "gemischt.pdf": ("Prüfbericht", "schließt", "Seite 1", "Seite 2", "Seite 3"),
    "skript.pdf": ("Prüfbericht", "schließt", "Seite 1"),
    "brief.docx": ("Prüfbericht", "schließt", "| Küche", "14,5"),
    "zahlen.xlsx": ("| Raum", "| Küche", "14,5"),
    "folien.pptx": ("Prüfbericht", "schließt", "| Küche"),
}
SCRIPTED = "FREMDSKRIPT"  # what the script of `skript.pdf` would show
MANY = 10_000  # the pages of `lang.pdf`, far beyond what the child takes
_A4 = (595, 842)


def _text(x: float, y: float, size: int, text: str) -> bytes:
    raw = text.encode("cp1252")
    for special in (b"\\", b"(", b")"):
        raw = raw.replace(special, b"\\" + special)
    return b"BT /F1 %d Tf %.1f %.1f Td (%s) Tj ET\n" % (size, x, y, raw)


def _page(number: int) -> bytes:
    """One page: a heading, a paragraph of ten lines, a table with rules, its number."""
    out = [_text(60, 770, 20, TITLE)]
    out += [_text(60, 735 - 16 * line, 11, SENTENCE) for line in range(10)]
    top, height, width = 540, 24, 150
    for row, cells in enumerate((HEAD, *ROWS)):
        for column, cell in enumerate(cells):
            out.append(_text(66 + width * column, top - height * row - 16, 11, cell))
    rows, columns = len(ROWS) + 1, len(HEAD)
    for row in range(rows + 1):
        y = top - height * row
        out.append(b"60 %d m %d %d l S\n" % (y, 60 + width * columns, y))
    for column in range(columns + 1):
        x = 60 + width * column
        out.append(b"%d %d m %d %d l S\n" % (x, top, x, top - height * rows))
    out.append(_text(60, 400, 11, f"Das war Seite {number} des Berichts."))
    return b"".join(out)


OPENING = b" /OpenAction << /S /JavaScript /JS (app.alert\\(%s\\)) >>"


def pdf(pages: int, *, script: bool = False) -> bytes:
    """A PDF written by hand: Helvetica in WinAnsi, real text, no picture. With `script`,
    one that runs JavaScript when a reader opens it."""
    opening = OPENING % repr(SCRIPTED).encode() if script else b""
    kids = " ".join(f"{4 + 2 * n} 0 R" for n in range(pages))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R%s >>" % opening,
        f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for n in range(pages):
        content = _page(n + 1)
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R"
            b" /Resources << /Font << /F1 3 0 R >> >> >>" % (*_A4, 5 + 2 * n)
        )
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content))
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    for number, body in enumerate(objects, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n%s\nendobj\n" % (number, body))
    start = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    out.writelines(b"%010d 00000 n \n" % offset for offset in offsets)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1))
    out.write(b"startxref\n%d\n%%%%EOF\n" % start)
    return out.getvalue()


def scanned(source: bytes, *, dpi: int = 200) -> bytes:
    """The pages of `source` as grey pictures, a little askew: no text in the file."""
    import pypdfium2

    pictures = [
        page.render(scale=dpi / 72, grayscale=True).to_pil().convert("L").rotate(0.4, fillcolor=255)
        for page in pypdfium2.PdfDocument(source)
    ]
    out = io.BytesIO()
    pictures[0].save(out, "PDF", resolution=dpi, save_all=True, append_images=pictures[1:])
    return out.getvalue()


def stamped(words: str = STAMP, *, width: float = 1.0) -> bytes:
    """A scanned page that carries a line of real text, as a stamp or a scanner's header
    does; its picture takes `width` of the page's (review M5 MB5-3)."""
    import pypdfium2
    import pypdfium2.raw as pdfium

    made = pypdfium2.PdfDocument(scanned(pdf(1)))
    page = made[0]
    for picture in page.get_objects():
        picture.transform(pypdfium2.PdfMatrix().scale(width, 1))
    size = 12.0 if len(words) < 60 else 3.0  # on the page as a whole
    line = pdfium.FPDFPageObj_NewTextObj(made, b"Helvetica", size)
    text = (words + "\0").encode("utf-16-le")
    pdfium.FPDFText_SetText(line, (ctypes.c_ushort * (len(text) // 2)).from_buffer_copy(text))
    pdfium.FPDFPageObj_Transform(line, 1, 0, 0, 1, 20, 20)
    pdfium.FPDFPage_InsertObject(page, line)
    page.gen_content()
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def mixed() -> bytes:
    """Three pages: text, scanned, text."""
    import pypdfium2

    text = pypdfium2.PdfDocument(pdf(3))
    made = pypdfium2.PdfDocument.new()
    made.import_pages(text, [0])
    made.import_pages(pypdfium2.PdfDocument(scanned(pdf(3))), [1])
    made.import_pages(text, [2])
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def docx() -> bytes:
    from docx import Document

    made = Document()
    made.add_heading(TITLE, level=1)
    made.add_paragraph(SENTENCE)
    table = made.add_table(rows=0, cols=len(HEAD))
    for cells in (HEAD, *ROWS):
        for cell, value in zip(table.add_row().cells, cells, strict=True):
            cell.text = value
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def xlsx() -> bytes:
    from openpyxl import Workbook

    made = Workbook()
    sheet = made.active
    assert sheet is not None
    sheet.title = "Räume"
    for cells in (HEAD, *ROWS):
        sheet.append(cells)
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def pptx() -> bytes:
    from pptx import Presentation
    from pptx.util import Inches

    made = Presentation()
    first = made.slides.add_slide(made.slide_layouts[1])
    first.shapes.title.text = TITLE
    first.placeholders[1].text = SENTENCE
    second = made.slides.add_slide(made.slide_layouts[5])
    second.shapes.title.text = "Räume"
    size = (Inches(1), Inches(2), Inches(8), Inches(3))
    table = second.shapes.add_table(len(ROWS) + 1, len(HEAD), *size).table
    for row, cells in enumerate((HEAD, *ROWS)):
        for column, value in enumerate(cells):
            table.cell(row, column).text = value
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def write(into: Path, pages: int = 3) -> None:
    into.mkdir(parents=True, exist_ok=True)
    text = pdf(pages)
    made = {
        "bericht.pdf": text,
        "scan.pdf": scanned(text),
        "stempel.pdf": stamped(),
        "gemischt.pdf": mixed(),
        "skript.pdf": pdf(1, script=True),
        "lang.pdf": pdf(MANY),
        "brief.docx": docx(),
        "zahlen.xlsx": xlsx(),
        "folien.pptx": pptx(),
    }
    for name, data in made.items():
        (into / name).write_bytes(data)


if __name__ == "__main__":
    write(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 3)
