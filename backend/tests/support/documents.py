"""PDF and Office files made by hand, with nothing but what a test is about: the readers
of `conversion/documents.py` see the same shapes in Word's, Excel's, PowerPoint's and
LibreOffice's files. Bodies are XML text; `run`, `para` and `cell` write the common ones."""

import io
import zipfile
from collections.abc import Mapping, Sequence

_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def relations(*of: tuple[str, str, str]) -> str:
    """(id, kind, target) each."""
    items = "".join(f'<Relationship Id="{i}" Type="{_REL}/{k}" Target="{t}"/>' for i, k, t in of)
    return f'<Relationships xmlns="{_PACKAGE}">{items}</Relationships>'


def package(main: str, parts: Mapping[str, str | bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as made:
        made.writestr("[Content_Types].xml", "<Types/>")
        made.writestr("_rels/.rels", relations(("r1", "officeDocument", main)))
        for name, content in parts.items():
            made.writestr(name, content)
    return buffer.getvalue()


def run(text: str, properties: str = "") -> str:
    return f'<w:r><w:rPr>{properties}</w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'


def para(text: str, properties: str = "") -> str:
    return f"<w:p><w:pPr>{properties}</w:pPr>{run(text)}</w:p>"


def docx(body: str, *, styles: str = "", footnotes: str = "", numbering: str = "") -> bytes:
    parts: dict[str, str | bytes] = {
        "word/document.xml": f'<w:document xmlns:w="{_W}"><w:body>{body}</w:body></w:document>',
        "word/_rels/document.xml.rels": relations(
            ("r1", "styles", "styles.xml"),
            ("r2", "footnotes", "footnotes.xml"),
            ("r3", "numbering", "numbering.xml"),
        ),
        "word/styles.xml": f'<w:styles xmlns:w="{_W}">{styles}</w:styles>',
        "word/numbering.xml": f'<w:numbering xmlns:w="{_W}">{numbering}</w:numbering>',
        "word/footnotes.xml": f'<w:footnotes xmlns:w="{_W}">{footnotes}</w:footnotes>',
    }
    return package("word/document.xml", parts)


def cell(place: str, value: str, *, kind: str = "n", style: int = 0) -> str:
    return f'<c r="{place}" t="{kind}" s="{style}"><v>{value}</v></c>'


def xlsx(
    sheets: Sequence[tuple[str, str, str]], *, strings: Sequence[str] = (), formats: str = ""
) -> bytes:
    """`sheets`: name, state and rows each; `formats`: what stands in `styles.xml`."""
    listed = "".join(
        f'<sheet name="{name}" sheetId="{n}" state="{state}" r:id="s{n}"/>'
        for n, (name, state, _) in enumerate(sheets)
    )
    shared = "".join(f"<si><t>{text}</t></si>" for text in strings)
    parts: dict[str, str | bytes] = {
        "xl/workbook.xml": f'<workbook xmlns="{_S}" xmlns:r="{_REL}"><sheets>{listed}</sheets>'
        "</workbook>",
        "xl/_rels/workbook.xml.rels": relations(
            ("t", "sharedStrings", "sharedStrings.xml"),
            ("f", "styles", "styles.xml"),
            *((f"s{n}", "worksheet", f"worksheets/{n}.xml") for n in range(len(sheets))),
        ),
        "xl/sharedStrings.xml": f'<sst xmlns="{_S}">{shared}</sst>',
        "xl/styles.xml": f'<styleSheet xmlns="{_S}">{formats}</styleSheet>',
    }
    for n, (_, _, rows) in enumerate(sheets):
        parts[f"xl/worksheets/{n}.xml"] = (
            f'<worksheet xmlns="{_S}"><sheetData>{rows}</sheetData></worksheet>'
        )
    return package("xl/workbook.xml", parts)


def shape(texts: Sequence[tuple[str, int]], placeholder: str | None = "body") -> str:
    """A slide's shape: a text and its level each."""
    mark = "" if placeholder is None else f'<p:nvPr><p:ph type="{placeholder}"/></p:nvPr>'
    words = "".join(
        f'<a:p><a:pPr lvl="{level}"/><a:r><a:t>{text}</a:t></a:r></a:p>' for text, level in texts
    )
    return f"<p:sp><p:nvSpPr>{mark}</p:nvSpPr><p:txBody>{words}</p:txBody></p:sp>"


def pptx(
    slides: Sequence[str], *, hidden: Sequence[int] = (), beside: Mapping[str, str] | None = None
) -> bytes:
    """`beside`: what the first slide names, its body by the relation's kind."""
    ids = "".join(f'<p:sldId id="{256 + n}" r:id="s{n}"/>' for n in range(len(slides)))
    parts: dict[str, str | bytes] = {
        "ppt/presentation.xml": f'<p:presentation xmlns:p="{_P}" xmlns:r="{_REL}">'
        f"<p:sldIdLst>{ids}</p:sldIdLst></p:presentation>",
        "ppt/_rels/presentation.xml.rels": relations(
            *((f"s{n}", "slide", f"slides/{n}.xml") for n in range(len(slides)))
        ),
    }
    for n, body in enumerate(slides):
        show = ' show="0"' if n in hidden else ""
        parts[f"ppt/slides/{n}.xml"] = (
            f'<p:sld xmlns:p="{_P}" xmlns:a="{_A}"{show}><p:cSld><p:spTree>{body}'
            "</p:spTree></p:cSld></p:sld>"
        )
    if beside:
        parts["ppt/slides/_rels/0.xml.rels"] = relations(
            *((f"b{n}", kind, f"../beside/{n}.xml") for n, kind in enumerate(beside))
        )
        for n, body in enumerate(beside.values()):
            parts[f"ppt/beside/{n}.xml"] = (
                f'<p:beside xmlns:p="{_P}" xmlns:a="{_A}">{body}</p:beside>'
            )
    return package("ppt/presentation.xml", parts)


def pdf(pages: Sequence[Sequence[str]], *, picture: bool = False) -> bytes:
    """Pages of lines (Latin-1); `picture`: a page without lines draws an image."""
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b""]
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    objects.append(
        b"<< /Type /XObject /Subtype /Image /Width 1 /Height 1 /BitsPerComponent 8"
        b" /ColorSpace /DeviceGray /Length 1 >>\nstream\n0\nendstream"
    )
    kids = []
    for lines in pages:
        shown = b"".join(
            b"(" + line.encode("cp1252").replace(b"(", b"\\(").replace(b")", b"\\)") + b") Tj T*\n"
            for line in lines
        )
        content = b"BT /F1 12 Tf 14 TL 72 720 Td\n" + shown + b"ET" if lines else b"/I Do"
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content))
        images = b"/XObject << /I 4 0 R >>" if picture and not lines else b""
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R"
            b" /Resources << /Font << /F1 3 0 R >> %s >> >>" % (len(objects), images)
        )
        kids.append(b"%d 0 R" % len(objects))
    objects[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(kids), len(kids))
    out, places = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"), []
    for number, content in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % place for place in places)
    out += b"trailer << /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    out += b"startxref\n%d\n%%%%EOF\n" % start
    return bytes(out)


def protected_pdf(password: str) -> bytes:
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf([["Geheim"]]))))
    writer.encrypt(password, "owner", algorithm="RC4-128")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def form_pdf(line: str, filled: Mapping[str, str | bool]) -> bytes:
    """One page and a form: a text field or, for a bool, a box each; „Kennwort“ is one."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (
        ArrayObject,
        DictionaryObject,
        NameObject,
        NumberObject,
        TextStringObject,
    )

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf([[line]]))))
    fields = ArrayObject()
    for name, value in filled.items():
        field = DictionaryObject({NameObject("/T"): TextStringObject(name)})
        if isinstance(value, bool):
            field[NameObject("/FT")] = NameObject("/Btn")
            field[NameObject("/V")] = NameObject("/Ja" if value else "/Off")
        else:
            field[NameObject("/FT")] = NameObject("/Tx")
            field[NameObject("/V")] = TextStringObject(value)
            field[NameObject("/Ff")] = NumberObject(1 << 13 if name == "Kennwort" else 0)
        fields.append(writer._add_object(field))
    writer.root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): fields})
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def scanned_pdf(line: str, width: int, height: int) -> bytes:
    """A page with a line of its own over a picture of that many pixels."""
    made = pdf([[line], []], picture=True)
    named = b"/XObject << /I 4 0 R >>"
    made = made.replace(named, b"").replace(b"/F1 3 0 R >> ", b"/F1 3 0 R >> " + named)
    made = made.replace(b" 8 0 R] /Count 2", b"] /Count 1")
    return made.replace(b"/Width 1 /Height 1", b"/Width %d /Height %d" % (width, height))
