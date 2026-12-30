"""A PowerPoint file's slides as Markdown (spec 2026-12-30), pure: slide after slide in
the order shown, each title a heading, the other texts as paragraphs or lists, tables
as tables. Left out: hidden slides, notes, comments, footers, slide numbers, charts,
SmartArt and pictures."""

from typing import IO

from app.modules.conversion import tables
from app.modules.conversion.document_text import Blocks
from app.modules.conversion.office_package import Package
from app.modules.conversion.office_xml import Broken, Enough, Handler
from app.modules.conversion.texts import MAX_CHARS, Markdown

_TITLES = ("title", "ctrTitle")
_PASSED_OVER = ("dt", "ftr", "hdr", "sldNum")  # date, footer, header, number
_LISTS = ("body", "obj", "")  # a placeholder without a type is a content one


class _Slides(Handler):
    def __init__(self) -> None:
        self.relations: list[str] = []

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "sldId":
            self.relations.append(attributes.get("r:id", ""))


class _Slide(Handler):
    SKIP = frozenset({"Fallback", "extLst"})

    def __init__(self) -> None:
        self.title: list[str] = []
        self.texts: list[list[tuple[str, int]]] = []  # per shape: a text and its level
        self.tables: dict[int, list[list[str]]] = {}  # by their place among the texts
        self.listed: set[int] = set()
        self.hidden = False
        self._placeholder: str | None = None
        self._shape: list[tuple[str, int]] = []
        self._parts: list[str] = []
        self._level = 0
        self._rows: list[list[str]] | None = None
        self._span = 1
        self._text = False
        self._size = 0

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "sld":
            self.hidden = attributes.get("show", "1") in ("0", "false")
        elif name == "sp":
            self._placeholder, self._shape = None, []
        elif name == "ph":
            self._placeholder = attributes.get("type", "")
        elif name == "p":
            self._parts, self._level = [], 0
        elif name == "pPr":
            level = attributes.get("lvl", "0")
            self._level = int(level) if level.isdecimal() else 0
        elif name == "t":
            self._text = True
        elif name == "br":
            self._parts.append("\n")
        elif name == "tbl":
            self._rows = []
        elif name == "tr" and self._rows is not None:
            self._rows.append([])
        elif name == "tc":
            self._shape = []

    def text(self, value: str) -> None:
        if self._text:
            self._parts.append(value)
            self._size += len(value)
            if self._size > MAX_CHARS:
                self.cut_short = True
                self.end("p")
                self._close()
                raise Enough

    def end(self, name: str) -> None:
        if name == "t":
            self._text = False
        elif name == "p":
            if (text := "".join(self._parts)).strip():
                self._shape.append((text, self._level))
            self._parts = []
        elif name == "tc" and self._rows:
            self._rows[-1].append(" ".join(text for text, _ in self._shape))
            self._shape = []
        elif name in ("sp", "tbl"):
            self._close()

    def _close(self) -> None:
        if self._rows is not None:
            self.tables[len(self.texts)] = self._rows
            self.texts.append([])
            self._rows = None
        elif self._placeholder in _TITLES:
            self.title += [text for text, _ in self._shape]
        elif self._shape and self._placeholder not in _PASSED_OVER:
            if self._placeholder in _LISTS and len(self._shape) > 1:
                self.listed.add(len(self.texts))
            self.texts.append(self._shape)
        self._shape, self._placeholder = [], None

    def write(self, blocks: Blocks) -> None:
        blocks.heading(" ".join(self.title), 2)
        for place, shape in enumerate(self.texts):
            if place in self.tables:
                table = tables.written(self.tables[place], max_rows=tables.MAX_DOCUMENT_ROWS)
                blocks.add(table.text)
                blocks.truncated |= table.truncated
            for text, level in shape:
                if place in self.listed:
                    blocks.item(text, level)
                else:
                    blocks.paragraph(text)


def from_pptx(file: IO[bytes]) -> Markdown:
    package = Package(file)
    main = package.main()
    slides, blocks = _Slides(), Blocks()
    package.read(main, slides)
    relations = package.relations(main)
    for relation in slides.relations:
        found = relations.get(relation)
        if found is None or found.kind != "slide" or blocks.full:
            continue
        slide = _Slide()
        try:
            package.read(found.target, slide)
        except Broken:
            blocks.truncated = True
        blocks.truncated |= slide.cut_short
        if not slide.hidden:
            slide.write(blocks)
    return blocks.markdown()
