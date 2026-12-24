"""What the check inside the convert image (`scripts/convert_check.py`) judges, on a
converted text alone (review M5 MB5-5): a word counts as the table's only in its row."""

import pytest

from scripts import convert_check
from scripts.convert_samples import EXPECTED, HEAD, ROWS

TEXT = """## Prüfbericht über die Größe der Räume

Die Tür im Flur schließt nicht, der Fußboden wölbt sich, und es zieht spürbar.

| Raum   | Fläche   | Höhe   |
|--------|----------|--------|
| Küche  | 14,5     | 2,60   |
| Büro   | 22,0     | 2,75   |
| Flur   | 8,3      | 2,55   |
"""


@pytest.mark.parametrize("name", convert_check.TABLES)
def test_a_whole_table_passes(name: str) -> None:
    assert convert_check.missing(name, TEXT) == []


@pytest.mark.parametrize("row", [HEAD, *ROWS])
def test_every_row_must_stand_as_a_row(row: tuple[str, ...]) -> None:
    line = next(line for line in TEXT.splitlines() if line.startswith(f"| {row[0]}"))
    behind = TEXT.replace(line + "\n", "") + "\n" + " ".join(row) + "\n"
    assert convert_check.missing("bericht.pdf", behind) == [f"without the row {row}"]


def test_a_cell_without_its_word_is_no_row() -> None:
    found = convert_check.missing("bericht.pdf", TEXT.replace("2,75  ", "      ") + "\n2,75\n")
    assert found == ["without the row ('Büro', '22,0', '2,75')"]


def test_a_scan_is_judged_by_its_words_alone() -> None:
    assert convert_check.missing("scan.pdf", " ".join(EXPECTED["scan.pdf"])) == []
    assert convert_check.missing("scan.pdf", TEXT.replace("Büro", "Bur0")) == ["without 'Büro'"]
