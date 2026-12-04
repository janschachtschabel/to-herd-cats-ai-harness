"""Every code an import counts as left out (`problems.CODES`, `importing.IMPORT_CODES`)
has a text in `de` and `en` under `calendars.importSkipped` (review M10 task 7b,
R7b-7), and every error code of the import route one under `errors`."""

import json
from pathlib import Path
from typing import Any

import pytest

from app.modules.calendars import importing
from app.modules.calendars.ical import problems

LOCALES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales"
ROUTE_ERRORS = ("calendar.import_too_large", "calendar.import_too_costly", "calendar.import_busy")


def _texts(locale: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((LOCALES / locale / "calendars.json").read_text())
    return loaded


def _at(texts: dict[str, Any], path: str) -> object:
    node: Any = texts
    for part in path.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    return node


@pytest.mark.parametrize("locale", ["de", "en"])
def test_every_skipped_code_has_its_text(locale: str) -> None:
    texts = _texts(locale)
    codes = sorted(problems.CODES | importing.IMPORT_CODES)
    missing = [c for c in codes if not isinstance(_at(texts, f"calendars.importSkipped.{c}"), str)]
    assert missing == []
    shown = _at(texts, "calendars.importSkipped.ical")
    assert isinstance(shown, dict) and sorted(f"ical.{k}" for k in shown) == codes


@pytest.mark.parametrize("locale", ["de", "en"])
def test_every_error_of_the_import_has_its_text(locale: str) -> None:
    texts = _texts(locale)
    assert [c for c in ROUTE_ERRORS if not isinstance(_at(texts, f"errors.{c}"), str)] == []
