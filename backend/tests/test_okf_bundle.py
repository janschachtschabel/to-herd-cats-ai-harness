"""Listings, the log and what is a bundle (`wiki/okf/{index,bundle}.py`)."""

import io
import zipfile
from datetime import date

import pytest

from app.modules.wiki.okf.bundle import Bundle, bundle_of, fill
from app.modules.wiki.okf.index import Listed, first_words, listed_in, listing, log, root_listing
from tests.test_vault_zip import pack

TYPED = "---\ntype: Note\n---\nText\n"
ROOT = '---\nokf_version: "0.3"\n---\n\n# A\n'


def test_a_listing_reads_back_in_its_order() -> None:
    entries = [
        Listed("Zwei [a|b]", "team/zwei", "Ein *Satz*."),
        Listed("Über uns", "team/über uns", folder=True),
    ]
    text = listing("team", entries)
    assert text == (
        "# Pages\n\n"
        "* [Zwei \\[a\\|b\\]](zwei.md) - Ein \\*Satz\\*.\n"
        "* [Über uns](%C3%BCber%20uns.md)\n\n"
        "# Subdirectories\n\n"
        "* [Über uns](%C3%BCber%20uns/)\n"
    )
    assert listed_in(text, "team") == [("team/zwei", "Zwei [a|b]"), ("team/über uns", "Über uns")]
    root = root_listing('Mein "Bereich"', "1.4.0", [], locked=True)
    assert root.startswith('---\nokf_version: "0.3"\ntitle: "Mein \\"Bereich\\""\n')


def test_a_log_names_each_day_once() -> None:
    day, before = date(2026, 12, 30), date(2026, 12, 1)
    assert log([(day, False, "A", "a"), (day, True, "B", "b/c d"), (before, True, "A", "a")]) == (
        "# Directory Update Log\n\n## 2026-12-30\n\n* **Update**: [A](a.md)\n"
        "* **Creation**: [B](b/c%20d.md)\n\n## 2026-12-01\n\n* **Creation**: [A](a.md)\n"
    )


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("# Titel\n\n```\ncode\n```\n\n**Fett** und [Link](/x) `y`.\nMehr", "Fett und Link y."),
        ("| a |\n|---|\n", ""),
        ("wort " * 60, " ".join(["wort"] * 32) + " …"),
        ("- Punkt", "- Punkt"),
    ],
)
def test_the_first_words_of_a_page(text: str, said: str) -> None:
    assert first_words(text) == said


def read(files: dict[str, bytes | str]) -> tuple[Bundle | None, list[tuple[str, str]]]:
    skipped: list[tuple[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(pack(files))) as zipped:
        found = bundle_of(zipped)
        if found:
            fill(found, zipped, lambda info, why: skipped.append((info.filename, why)))
    return found, skipped


def test_a_bundle_in_a_folder_is_found_by_its_version() -> None:
    found, skipped = read(
        {
            "repo/README.md": "Das Repository",
            "repo/kb/index.md": ROOT,
            "repo/kb/log.md": "# Log",
            "repo/kb/a.md": "ohne type [[Link]]",
            "repo/kb/.obsidian/app.json": "{}",
            "repo/kb/t/index.md": "# T",
            "repo/kb/t/log.md": "# Log",
            "repo/kb/t/b.md": TYPED,
            "repo/kb/t/c.sql": "select 1",
        }
    )
    assert found is not None
    assert (found.root, found.own) == (["repo", "kb"], False)
    assert (set(found.concepts), set(found.listings)) == ({"a", "t/b"}, {"", "t"})
    assert set(found.files) == {"t/c.sql"}
    assert skipped == [
        ("repo/README.md", "outside_bundle"),
        ("repo/kb/index.md", "reserved"),
        ("repo/kb/log.md", "reserved"),
        ("repo/kb/t/log.md", "reserved"),
    ]


@pytest.mark.parametrize(
    ("files", "is_one"),
    [
        ({"a.md": TYPED, "index.md": "# A", "README.md": "x"}, True),
        ({"a.md": TYPED, "b.md": "kein type"}, False),
        ({"a.md": TYPED, ".obsidian/app.json": "{}"}, False),
        ({"a.md": TYPED + "[[B]]"}, False),
        ({"a.md": '---\ntitle: "A"\nstatus: "published"\ntags: []\ntype: X\n---\n'}, False),
        ({"a.md": "---\nno_ai: true\ntype: X\n---\n"}, True),
        ({"index.md": ROOT, "_attachments/manifest.json": "{}"}, False),
        ({"index.md": ROOT, ".obsidian/app.json": "{}"}, True),
        ({"index.md": "# A"}, False),
        ({"bild.png": b"x"}, False),
    ],
)
def test_what_is_a_bundle(files: dict[str, bytes | str], is_one: bool) -> None:
    assert (read(files)[0] is not None) == is_one
