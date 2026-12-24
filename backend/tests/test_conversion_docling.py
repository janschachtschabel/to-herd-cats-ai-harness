"""Real Docling, no stand-in: needs Docling's environment (`backend/convert`), so these
tests run where `HERD_TEST_DOCLING_PYTHON` names its interpreter. Office files need no
model; the PDF tests also need the fetched ones (`HERD_TEST_DOCLING_MODELS`) and
Tesseract with its data. The workflow Models runs the same checks inside the image
(`scripts/convert_check.py`)."""

import os
import subprocess
from pathlib import Path

import pytest

from app.modules.conversion.docling_bounded import Limits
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
