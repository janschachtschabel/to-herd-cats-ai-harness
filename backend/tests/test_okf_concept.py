"""A page as an OKF concept and back (`wiki/okf/concept.py`, spec 2026-12-30-okf)."""

import pytest
import yaml

from app.modules.wiki.okf.concept import LOCK, RAW, Concept, read_concept, write_concept
from app.modules.wiki.vault import notes

FOREIGN = """---
type: BigQuery Table # their word
title: "Orders: 2026"
tags: [sales, "a, b"]
status: deprecated
superseded_by: /tables/orders-2.md
generated: {by: ref/1, at: "2026-05-28T14:30:00Z"}
verified:
  - {by: "human:x", at: "2026-06-01T00:00:00Z"}
---

Text.
"""


def front(text: str) -> dict[str, object]:
    return dict(yaml.safe_load(notes.front_of(text)))


def test_a_foreign_concept_comes_out_as_it_came_in() -> None:
    concept = read_concept(FOREIGN, "orders")
    assert (concept.title, concept.typed, concept.draft) == ("Orders: 2026", True, False)
    assert concept.tags == ["sales", "a, b"]
    assert "type: BigQuery Table # their word" in concept.properties
    again = write_concept(
        concept.title, concept.body, properties=concept.properties, tags=concept.tags
    )
    assert front(again) == front(FOREIGN)
    assert read_concept(again, "orders") == concept


def test_a_page_of_the_app_has_the_type_of_the_app_only_outside() -> None:
    text = write_concept("Übersicht", "Text.\n", tags=["Büro"], draft=True, locked=True)
    assert front(text) == {
        "type": "Wiki Page",
        "title": "Übersicht",
        "tags": ["Büro"],
        "status": "draft",
        LOCK: True,
    }
    assert read_concept(text, "x") == Concept(
        "Übersicht", True, True, True, ["Büro"], "", "Text.\n"
    )


def test_who_made_the_text_replaces_what_the_page_brought() -> None:
    brought = "generated: {by: ref/1, at: '2026-05-28'}\nowner: team"
    text = write_concept("A", "", properties=brought, generated=("human:1", "2026-12-01T00:00:00Z"))
    assert front(text)["generated"] == {"by": "human:1", "at": "2026-12-01T00:00:00Z"}
    assert front(text)["owner"] == "team"
    assert front(write_concept("A", "", properties=brought))["generated"] == {
        "by": "ref/1",
        "at": "2026-05-28",
    }


@pytest.mark.parametrize(
    "properties",
    ["a: [1", "a: 1\na: 2", "nur Text", "type: [a, b]", "type: 7", "a: b\x7f", "x: *y"],
)
def test_properties_no_reader_takes_travel_as_text(properties: str) -> None:
    text = write_concept("T\x7f\u2028", "B", properties=properties)
    data = front(text)
    assert (data["type"], data[RAW]) == ("Wiki Page", properties)
    assert read_concept(text, "t").properties == properties


@pytest.mark.parametrize(
    ("text", "title", "tags", "typed"),
    [
        ("Nur Text.", "Mein konzept", [], False),
        ("# Kopf\n\nText", "Kopf", [], False),
        ("---\ntype: A\ntags: rot, blau\n---\n", "Mein konzept", ["rot, blau"], True),
        ("---\ntype:\ntitle: 2026-01-02\n---\n", "2026-01-02", [], False),
        ("\ufeff---\r\ntype: A\r\ntitle: 7\r\n---\r\nx", "7", [], True),
    ],
)
def test_reading_is_lenient(text: str, title: str, tags: list[str], typed: bool) -> None:
    concept = read_concept(text, "mein-konzept")
    assert (concept.title, concept.tags, concept.typed) == (title, tags, typed)


def test_a_front_matter_in_doubt_locks_only_when_it_names_the_lock() -> None:
    broken = "---\ntype: A\nstatus: draft\nb: [1\n{}---\nx"
    assert not read_concept(broken.format(""), "s").no_ai
    concept = read_concept(broken.format(f"{LOCK}: true\n"), "s")
    assert concept.no_ai and concept.draft and "b: [1" in concept.properties
    assert read_concept(f"---\ntype: A\n{LOCK}: vielleicht\n---\n", "s").no_ai
    assert not read_concept(f"---\ntype: A\n{LOCK}: false\n---\n", "s").no_ai


def test_a_status_the_app_does_not_lead_stays() -> None:
    text = "---\ntype: A\nstatus: stable\n---\n"
    assert read_concept(text, "s").properties == "type: A\nstatus: stable"
