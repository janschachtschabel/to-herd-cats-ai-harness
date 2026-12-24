"""Real Docling, no stand-in: needs Docling's environment (`backend/convert`), so these
tests run where `HERD_TEST_DOCLING_PYTHON` names its interpreter. Office files need no
model; the PDF tests also need the fetched ones (`HERD_TEST_DOCLING_MODELS`) and
Tesseract with its data. The workflow Models runs the same checks inside the image
(`scripts/convert_check.py`)."""

import json
import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from app.modules.conversion.docling_bounded import Limits, TooLarge, convert_docling
from scripts import convert_check, convert_samples

PYTHON = os.environ.get("HERD_TEST_DOCLING_PYTHON")
MODELS = os.environ.get("HERD_TEST_DOCLING_MODELS")
ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(PYTHON is None, reason="HERD_TEST_DOCLING_PYTHON is not set")
with_models = pytest.mark.skipif(MODELS is None, reason="HERD_TEST_DOCLING_MODELS is not set")


@pytest.fixture(scope="module")
def samples(tmp_path_factory: pytest.TempPathFactory) -> Path:
    made = tmp_path_factory.mktemp("samples")
    script = ROOT / "scripts" / "convert_samples.py"
    subprocess.run([str(PYTHON), str(script), str(made)], check=True)  # noqa: S603
    return made


@pytest.fixture
def limits(tmp_path: Path) -> Limits:
    return Limits(Path(str(PYTHON)), Path(MODELS or tmp_path), 300, 4096, True)


def test_the_samples_and_what_they_must_hold_belong_together(samples: Path) -> None:
    assert {path.name for path in samples.iterdir()} == {*convert_samples.EXPECTED, "lang.pdf"}


@pytest.mark.parametrize("name", convert_check.OFFICE)
async def test_an_office_file(samples: Path, limits: Limits, name: str) -> None:
    assert await convert_check.converted(samples, name, limits) == []


def test_a_table_of_doclings_own_classes_keeps_every_word() -> None:
    """Review M5 MB5-1: what `table_words` relies on in Docling (the document shares the
    table's cells, `insert_text`, where the text cells lie), without a model."""
    ran = subprocess.run(  # noqa: S603
        [str(PYTHON), "-m", "tests.support.docling_tables"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )
    lost_word, lost_row, no_place = json.loads(ran.stdout)
    for text, truncated in (lost_word, lost_row, no_place):
        lines = [line.replace(" ", "") for line in text.splitlines() if line.startswith("|")]
        assert [*lines[:1], *lines[2:]] == [
            "|Raum|Fläche|Höhe|",
            "|Küche|14,5|2,60|",
            "|Büro|22,0|2,75|",
            "|Flur|8,3|2,55|",
        ]
        assert truncated is False
    behind = no_place[0].splitlines()[-1]
    assert behind.startswith("a|b") and "c" in behind


STAMPED = """
import json, sys
from pathlib import Path
import pypdfium2
from app.modules.conversion.docling_child import pdf_pages
from scripts.convert_samples import stamped
into = Path(sys.argv[1])
said = []
for name, letters, width in (("stamp", 40, 1.0), ("small", 40, 0.5), ("long", 200, 1.0),
                             ("number", 2, 0.2)):
    (into / name).write_bytes(stamped("x" * letters, width=width))
    said.append([name, *pdf_pages(into / name, ocr=True)])
said.append(["off", *pdf_pages(into / "stamp", ocr=False)])
json.dump(said, sys.stdout)
"""


def test_a_scan_with_a_little_text_is_read_by_ocr(tmp_path: Path) -> None:
    """Review M5 MB5-3: a stamp or a header line in the text layer does not hide the
    picture that covers the page; a small picture or a page of text does not count."""
    ran = subprocess.run(  # noqa: S603
        [str(PYTHON), "-c", STAMPED, str(tmp_path)], cwd=ROOT, capture_output=True, check=True
    )
    x = "x" * 40
    assert json.loads(ran.stdout) == [
        ["stamp", [[True, 1, 1]], {"1": x}],
        ["small", [[False, 1, 1]], {}],
        ["long", [[False, 1, 1]], {}],
        ["number", [[True, 1, 1]], {"1": "xx"}],
        ["off", [[False, 1, 1]], {}],
    ]


LONG = """
import io, re, sys, zipfile
from openpyxl import Workbook
from pptx import Presentation
book, show = Workbook(), Presentation()
for number in range(200):
    book.create_sheet(f"Blatt {number}")
    show.slides.add_slide(show.slide_layouts[6])
show.slides.add_slide(show.slide_layouts[6])
def named(text):
    return re.sub(r"\\b(?:sheet|slide)([0-9]+[.]xml)", r"teil\\1", text)
for made, name in ((book, "lang.xlsx"), (show, "lang.pptx")):
    plain = io.BytesIO()
    made.save(plain)
    with zipfile.ZipFile(plain) as old, zipfile.ZipFile(f"{sys.argv[1]}/{name}", "w") as new:
        for part in old.namelist():
            data = old.read(part)
            if part.endswith((".rels", "Types].xml")):
                data = named(data.decode()).encode()
            new.writestr(named(part), data)
"""


@pytest.mark.parametrize("name", ["lang.xlsx", "lang.pptx"])
async def test_sheets_and_slides_count_whatever_their_parts_are_called(
    tmp_path: Path, limits: Limits, name: str
) -> None:
    """Review RA8-11: 201 of them, as another program than Office writes them."""
    subprocess.run([str(PYTHON), "-c", LONG, str(tmp_path)], check=True)  # noqa: ASYNC221, S603
    with zipfile.ZipFile(tmp_path / name) as made:
        assert sum("/teil" in part and part.endswith(".xml") for part in made.namelist()) == 201
    with pytest.raises(TooLarge):
        await convert_docling(tmp_path / name, convert_check.MIMES[Path(name).suffix], limits)


async def test_ten_thousand_pages_are_refused_before_a_model_loads(
    samples: Path, limits: Limits
) -> None:
    assert await convert_check.refused_when_long(samples, limits) == []


async def test_the_wall_time_ends_docling_itself(samples: Path, limits: Limits) -> None:
    assert await convert_check.ended_in_time(samples, limits, "brief.docx") == []


@with_models
@pytest.mark.parametrize("name", convert_check.WITH_MODELS)
async def test_a_pdf(samples: Path, limits: Limits, name: str) -> None:
    assert await convert_check.converted(samples, name, limits) == []
