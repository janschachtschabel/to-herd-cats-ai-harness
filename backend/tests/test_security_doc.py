"""docs/SECURITY.md and its German copy docs/de/SICHERHEIT.md keep one row per ASVS
5.0.0 requirement of levels 1 and 2 (both languages since the plan zweisprachige Doku,
decision 5)."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[2] / "docs"
ROW = re.compile(
    r"^\| (V\d+\.\d+) \| (V\d+\.\d+\.\d+) \| (L[12]) \| [^|]+ \| ([^|]+) \| ([^|]+) \|$"
)
# ASVS 5.0.0 (tag v5.0.0): 70 requirements at level 1, 183 at level 2.
LEVEL_COUNTS = {"L1": 70, "L2": 183}


@dataclass(frozen=True)
class Language:
    doc: Path
    met: str
    not_applicable: str
    gap: str
    deviation: str

    @property
    def statuses(self) -> set[str]:
        return {self.met, self.not_applicable, self.gap}


ENGLISH = Language(DOCS / "SECURITY.md", "met", "not applicable", "gap", "deviation")
GERMAN = Language(
    DOCS / "de" / "SICHERHEIT.md", "erfüllt", "nicht anwendbar", "Lücke", "Abweichung"
)
LANGUAGES = pytest.mark.parametrize("lang", [ENGLISH, GERMAN], ids=["en", "de"])


def _rows(doc: Path) -> list[tuple[str, str, str, str, str]]:
    lines = doc.read_text(encoding="utf-8").splitlines()
    return [m.groups() for line in lines if (m := ROW.match(line))]  # type: ignore[misc]


@LANGUAGES
def test_every_level_one_and_two_requirement_has_exactly_one_row(lang: Language) -> None:
    rows = _rows(lang.doc)
    ids = [row[1] for row in rows]
    assert len(ids) == len(set(ids)), "a requirement appears twice"
    assert Counter(row[2] for row in rows) == LEVEL_COUNTS
    for section, number, *_ in rows:
        assert number.startswith(section + "."), number


@LANGUAGES
def test_every_row_has_a_known_status_and_evidence(lang: Language) -> None:
    for _, number, _, status, evidence in _rows(lang.doc):
        assert status.strip() in lang.statuses, number
        assert len(evidence.strip()) >= 5, number


@LANGUAGES
def test_every_gap_names_its_question_and_its_plan_and_the_counts_agree(
    lang: Language,
) -> None:
    """Every gap names Jan's question (J3, J7 to J14) and either the task that closes
    it (Task 16, M9b Task 18) or that it stays a documented deviation."""
    rows = _rows(lang.doc)
    for _, number, _, status, evidence in rows:
        if status.strip() == lang.gap:
            assert re.search(r"\bJ\d+\b", evidence), number
            assert re.search(rf"Task 1[68]\b|{lang.deviation}", evidence), number
    counts = Counter(row[3].strip() for row in rows)
    text = lang.doc.read_text(encoding="utf-8")
    for status, count in counts.items():
        assert f"**{count} {status}**" in text, status


def test_both_languages_hold_the_same_requirements_with_the_same_status() -> None:
    english = {row[1]: row[3].strip() for row in _rows(ENGLISH.doc)}
    german = {row[1]: row[3].strip() for row in _rows(GERMAN.doc)}
    assert english.keys() == german.keys()
    words = {
        GERMAN.met: ENGLISH.met,
        GERMAN.not_applicable: ENGLISH.not_applicable,
        GERMAN.gap: ENGLISH.gap,
    }
    assert {number: words[status] for number, status in german.items()} == english


def test_the_prepared_release_note_names_the_same_counts() -> None:
    """`docs/RELEASE-1.1.0.md` (German) repeats the summary (review G5-4)."""
    counts = Counter(row[3].strip() for row in _rows(GERMAN.doc))
    note = (DOCS / "RELEASE-1.1.0.md").read_text(encoding="utf-8")
    said = " ".join(note.split())
    sentence = (
        f"ASVS 5.0: {counts['erfüllt']} erfüllt, {counts['nicht anwendbar']} nicht "
        f"anwendbar, {counts['Lücke']} Lücken"
    )
    assert sentence in said
