"""Module review of M5 rest, angle B (document conversion): proofs of the findings in
`.superpowers/sdd/m5/review-m5-module-b.md`. Each test fails at the reviewed head
68945d9 and should pass once its finding is fixed.

MB5-1: a table's words that Docling's table model puts into no cell are lost without a
sign. MB5-2: PDF files that wait while HERD_CONVERT_DOCLING is off are reported as late
for ever (the alert `HerdDoclingLagging`)."""

import enum
import sys
import types
from datetime import timedelta
from types import SimpleNamespace as Fake
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.modules.conversion import docling_child
from app.modules.wiki.conversion_gauges import conversion_gauges, update_conversion_gauges
from tests.factories_conversion import uploaded
from tests.factories_wiki import Wiki, new_page

ROWS = (
    ("Raum", "Fläche", "Höhe"),
    ("Küche", "14,5", "2,60"),
    ("Büro", "22,0", "2,75"),
    ("Flur", "8,3", "2,55"),
)
HEIGHT = 842.0


class _Status(enum.Enum):
    SUCCESS = "success"


class _Box:
    """`docling_core`'s BoundingBox as far as Docling's own matching needs it."""

    def __init__(self, left: float, top: float, right: float, bottom: float) -> None:
        self.l, self.t, self.r, self.b = left, top, right, bottom

    def to_bounding_box(self) -> "_Box":
        return self

    def to_top_left_origin(self, page_height: float) -> "_Box":
        return _Box(self.l, page_height - self.t, self.r, page_height - self.b)


class _Document:
    """The document of one page with one table, written as Docling writes it."""

    def __init__(self, item: Any) -> None:
        self.tables = [item]
        self.pages = {1: Fake(size=Fake(width=595.0, height=HEIGHT))}
        self.after: list[str] = []

    def insert_text(self, *, sibling: Any, label: Any, text: str, after: bool = True) -> None:
        self.after.append(text)

    def export_to_markdown(self, **_: object) -> str:
        lines = [f"| {' | '.join(c.text for c in line)} |" for line in self.tables[0].data.grid]
        lines.insert(1, "|---|---|---|")
        return "\n".join(["\n".join(lines), *self.after])


def _converted(lost: str) -> Any:
    """A ConversionResult as Docling 2.159.1 leaves it (read in its source): the table's
    text cells stay on `cluster.cells`, the model's boxes on `table_cells`; the box of
    `lost` lies beside its words, so Docling gave that cell no text."""
    words: list[Any] = []
    cells: list[Any] = []
    for r, row in enumerate(ROWS):
        for c, text in enumerate(row):
            left, top = 66.0 + 150 * c, 310.0 + 24 * r
            at = _Box(left, top, left + 6 * len(text), top + 11)
            words.append(Fake(index=len(words), text=text, rect=at))
            missed = text == lost
            cells.append(
                Fake(
                    text="" if missed else text,
                    bbox=_Box(500, top, 506, top + 11) if missed else at,
                    start_row_offset_idx=r,
                    end_row_offset_idx=r + 1,
                    start_col_offset_idx=c,
                    end_col_offset_idx=c + 1,
                    row_span=1,
                    col_span=1,
                    column_header=r == 0,
                )
            )
    cluster = Fake(id=1, label="table", bbox=_Box(60, 302, 510, 398), cells=words, children=[])
    table = Fake(
        id=1, page_no=1, label="table", cluster=cluster, num_rows=4, num_cols=3, table_cells=cells
    )
    grid = [cells[at : at + 3] for at in range(0, 12, 3)]
    data = Fake(table_cells=list(cells), num_rows=4, num_cols=3, grid=grid)
    box = _Box(60, HEIGHT - 302, 510, HEIGHT - 398)
    page = Fake(
        page_no=1,
        size=Fake(width=595.0, height=HEIGHT),
        predictions=Fake(
            layout=Fake(clusters=[cluster]), tablestructure=Fake(table_map={1: table})
        ),
    )
    return Fake(
        status=_Status.SUCCESS,
        document=_Document(Fake(data=data, prov=[Fake(page_no=1, bbox=box)])),
        pages=[page],
        assembled=Fake(elements=[table], body=[table], headers=[]),
    )


@pytest.fixture
def docling(monkeypatch: pytest.MonkeyPatch) -> None:
    """The one name `_markdown` imports of Docling, which is not installed here."""
    models = types.ModuleType("docling.datamodel.base_models")
    models.ConversionStatus = _Status  # type: ignore[attr-defined]
    for name in ("docling", "docling.datamodel"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, models.__name__, models)


@pytest.mark.usefixtures("docling")
def test_mb5_1_a_table_keeps_the_words_docling_found_no_cell_for() -> None:
    whole = docling_child._markdown(_converted(lost=""))
    assert "| Büro | 22,0 | 2,75 |" in whole.text and not whole.truncated

    found = docling_child._markdown(_converted(lost="2,75"))
    assert "2,75" in found.text, (found.text, found.truncated)


async def test_mb5_2_files_that_wait_while_docling_is_off_are_not_late(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    page = await new_page(wiki.editor, wiki.space_id, "Abgeschaltet")
    await uploaded(wiki.editor, page, "bericht.pdf", b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n")
    later = utcnow() + timedelta(hours=3)
    await update_conversion_gauges(session, later)
    assert conversion_gauges().docling_lag._value.get() > 3600  # nobody converts: the alert

    monkeypatch.setattr(get_settings(), "convert_docling", False)
    await update_conversion_gauges(session, later)
    assert conversion_gauges().docling_lag._value.get() == 0
