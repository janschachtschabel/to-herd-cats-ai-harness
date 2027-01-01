"""The blocks of a Markdown text as Word's paragraphs and tables. Walks the parser's
flat list of tokens once, with a stack of the lists it stands in."""

from collections.abc import Sequence
from dataclasses import dataclass, field

from markdown_it.token import Token

from app.modules.office.docx_runs import Links, run, runs
from app.modules.office.docx_styles import LEVELS, STEP, TEXT_WIDTH

MAX_COLUMNS = 40  # Word takes 63; narrower ones cannot be read on a page
_BOXES = {"[ ] ": "☐ ", "[x] ": "☑ ", "[X] ": "☑ "}
_SIDES = ("top", "left", "bottom", "right", "insideH", "insideV")
_BORDERS = "".join(f'<w:{side} w:val="single" w:sz="4" w:color="B8C4D6"/>' for side in _SIDES)
_RULE = (
    '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="B8C4D6"/>'
    "</w:pBdr></w:pPr></w:p>"
)


class TooManyColumns(ValueError):
    """A table wider than a page can show."""


@dataclass(slots=True)
class _List:
    number: int
    first: bool = False  # the item's first paragraph, which carries its sign


@dataclass(slots=True)
class _Table:
    rows: list[list[Token]] = field(default_factory=list)
    sides: list[str] = field(default_factory=list)


_CONTAINERS = ("bullet_list_open", "ordered_list_open", "table_open", "list_item_close")


class Blocks:
    def __init__(self, links: Links) -> None:
        self.links = links
        self.starts: list[int] = []  # of each numbered list (`docx_styles.numbering`)
        self.out: list[str] = []
        self.lists: list[_List] = []
        self.quotes = 0
        self.table: _Table | None = None
        self.style = ""

    def add(self, tokens: Sequence[Token]) -> None:
        for token in tokens:
            self._token(token)

    def _token(self, token: Token) -> None:
        if token.type in _CONTAINERS and self.lists and self.lists[-1].first:
            # What an item begins with a list or a table is numbered above it; so is an
            # item without any words.
            self._paragraph("ListParagraph", "")
        match token.type:
            case "inline":
                self._inline(token)
            case "heading_open":
                self.style = f"Heading{token.tag[1:]}"
            case "heading_close":
                self.style = ""
            case "bullet_list_open":
                self.lists.append(_List(1))
            case "ordered_list_open":
                start = int(token.attrGet("start") or 0) if "start" in token.attrs else 1
                self.starts.append(min(start, 32_767))  # Word counts no further
                self.lists.append(_List(len(self.starts) + 1))
            case "bullet_list_close" | "ordered_list_close":
                self.lists.pop()
            case "list_item_open":
                self.lists[-1].first = True
            case "blockquote_open":
                self.quotes += 1
            case "blockquote_close":
                self.quotes -= 1
            case "fence" | "code_block":
                self._paragraph("CodeBlock", run(token.content.rstrip("\n")))
            case "hr":
                self.out.append(_RULE)
            case "table_open":
                self.table = _Table()
            case "tr_open":
                self._table().rows.append([])
            case "th_open":
                self._table().sides.append(str(token.attrGet("style") or "")[11:])
            case "table_close":
                self._close_table()

    def _table(self) -> _Table:
        assert self.table is not None  # rows and cells stand in a table alone
        return self.table

    def _inline(self, token: Token) -> None:
        if self.table is not None:
            self.table.rows[-1].append(token)
            return
        children = token.children or []
        box = ""
        if self.lists and self.lists[-1].first and children and children[0].type == "text":
            box = _BOXES.get(children[0].content[:4], "")
            if box:
                children[0].content = children[0].content[4:]
        style = self.style or ("Quote" if self.quotes else "ListParagraph" if self.lists else "")
        self._paragraph(style, run(box) + runs(children, self.links))

    def _paragraph(self, style: str, words: str) -> None:
        properties = f'<w:pStyle w:val="{style}"/>' if style else ""
        level = min(len(self.lists), LEVELS)
        if self.lists and self.lists[-1].first:
            self.lists[-1].first = False
            properties += (
                f'<w:numPr><w:ilvl w:val="{level - 1}"/>'
                f'<w:numId w:val="{self.lists[-1].number}"/></w:numPr>'
            )
        elif (left := STEP * (level + max(self.quotes - (level == 0), 0))) > 0:
            properties += f'<w:ind w:left="{left}"/>'
        self.out.append(f"<w:p><w:pPr>{properties}</w:pPr>{words}</w:p>")

    def _close_table(self) -> None:
        table = self._table()
        self.table = None
        columns = len(table.sides)
        if columns > MAX_COLUMNS:
            raise TooManyColumns
        widths = _widths(table.rows, columns)
        grid = "".join(f'<w:gridCol w:w="{width}"/>' for width in widths)
        self.out.append(
            f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/>'
            f"<w:tblBorders>{_BORDERS}</w:tblBorders>"
            '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="100" w:type="dxa"/>'
            f'<w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid}'
            "</w:tblGrid>"
        )
        for at, row in enumerate(table.rows):
            head = "<w:tblHeader/>" if at == 0 else ""
            self.out.append(f"<w:tr><w:trPr><w:cantSplit/>{head}</w:trPr>")
            for cell, width, side in zip(row, widths, table.sides, strict=True):
                self.out.append(self._cell(cell, width, side, head=at == 0))
            self.out.append("</w:tr>")
        # Without a paragraph between them Word makes one table of two.
        self.out.append('</w:tbl><w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')

    def _cell(self, cell: Token, width: int, side: str, *, head: bool) -> str:
        shade = '<w:shd w:val="clear" w:color="auto" w:fill="E7ECF3"/>' if head else ""
        place = f'<w:jc w:val="{side}"/>' if side in ("center", "right") else ""
        words = runs(cell.children or [], self.links, bold=head)
        return (
            f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}</w:tcPr>'
            f'<w:p><w:pPr><w:pStyle w:val="TableText"/>{place}</w:pPr>{words}</w:p></w:tc>'
        )


def _widths(rows: list[list[Token]], columns: int) -> list[int]:
    """Columns as wide as what they hold asks for, between a floor and a share, together
    exactly the width of the text."""
    longest = [max(len(row[at].content) for row in rows) for at in range(columns)]
    wanted = [min(max(length, 6), 60) for length in longest]
    widths = [TEXT_WIDTH * want // sum(wanted) for want in wanted]
    widths[-1] += TEXT_WIDTH - sum(widths)
    return widths
