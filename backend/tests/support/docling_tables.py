"""Run by Docling's own interpreter (`tests/test_conversion_docling.py`): a table as its
table model leaves it, made of Docling's real classes and shown as its reading order
shows it, through `docling_child._markdown`. Prints the Markdown of three: a cell without
its words, a row left out, words with no place (review M5 MB5-1)."""

import json
import sys
from types import SimpleNamespace

from docling.datamodel.base_models import AssembledUnit, Cluster, ConversionStatus, Table
from docling.models.stages.reading_order.readingorder_model import ReadingOrderModel
from docling_core.types.doc import BoundingBox, DocItemLabel, DoclingDocument, Size, TableCell
from docling_core.types.doc.page import BoundingRectangle, TextCell

from app.modules.conversion import docling_child

LINES = (
    ("Raum", "Fläche", "Höhe"),
    ("Küche", "14,5", "2,60"),
    ("Büro", "22,0", "2,75"),
    ("Flur", "8,3", "2,55"),
)


def at(line: int, column: int, text: str) -> BoundingBox:
    left, top = 66 + 150 * column, 310 + 24 * line
    return BoundingBox(l=left, r=left + 6 * len(text), t=top, b=top + 11)


def shown(rows: tuple[int, ...], lost: str = "", stray: str = "") -> tuple[str, bool]:
    """The table with the model's rows on these lines of the page."""
    printed = [
        (text, at(r, c, text)) for r, line in enumerate(LINES) for c, text in enumerate(line)
    ]
    if stray:
        printed.append((stray, at(1, 1, "").model_copy(update={"l": 270.0, "r": 330.0, "b": 345})))
    words = [
        TextCell(
            index=n,
            rect=BoundingRectangle.from_bounding_box(box),
            text=text,
            orig=text,
            from_ocr=False,
        )
        for n, (text, box) in enumerate(printed)
    ]
    cells = [
        TableCell(
            bbox=None if text == lost else at(line, column, text),
            text="" if text == lost else text,
            start_row_offset_idx=row,
            end_row_offset_idx=row + 1,
            start_col_offset_idx=column,
            end_col_offset_idx=column + 1,
            column_header=row == 0,
        )
        for row, line in enumerate(rows)
        for column, text in enumerate(LINES[line])
    ]
    label = DocItemLabel.TABLE
    cluster = Cluster(id=1, label=label, bbox=BoundingBox(l=60, t=302, r=510, b=398), cells=words)
    table = Table(
        otsl_seq=[],
        table_cells=cells,
        num_rows=len(rows),
        num_cols=3,
        id=1,
        page_no=1,
        cluster=cluster,
        label=label,
    )
    document = DoclingDocument(name="x")
    document.add_page(page_no=1, size=Size(width=595, height=842))
    ReadingOrderModel._add_table_element(ReadingOrderModel, table, document)
    result = SimpleNamespace(
        status=ConversionStatus.SUCCESS,
        document=document,
        assembled=AssembledUnit(elements=[table], body=[table]),
    )
    if stray:  # as a page OCR read is written: by its number
        found = docling_child._markdown(result, [1], {1: "Raum"})
    else:
        found = docling_child._markdown(result)
    return found.text, found.truncated


if __name__ == "__main__":
    made = [
        shown((0, 1, 2, 3), lost="2,75"),
        shown((0, 1, 3)),
        shown((0, 1, 2, 3), stray="a|b *c*"),
    ]
    json.dump(made, sys.stdout)
