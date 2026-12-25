"""The pure half of the Obsidian integration: names, a note's text, links and tags."""

import uuid

import pytest

from app.modules.wiki.vault import links, names, notes
from app.modules.wiki.vault.links import FileRef

IMAGE = uuid.UUID("01920000-0000-7000-8000-000000000001")
PDF = uuid.UUID("01920000-0000-7000-8000-000000000002")


@pytest.mark.parametrize(
    ("title", "stem"),
    [
        ("Handbuch", "Handbuch"),
        ("Was ist das?", "Was ist das"),
        ("Plan: A/B [neu] #1", "Plan A B neu 1"),
        ("...versteckt...", "versteckt"),
        ("???", "Seite"),
        ("CON", "CON_"),
        ("u\u0308ber", "\u00fcber"),
    ],
)
def test_a_title_becomes_a_file_name(title: str, stem: str) -> None:
    assert names.stem_of(title) == stem
    assert names.stem_of(stem) == stem


def test_a_long_name_fits_a_file_system() -> None:
    assert len(names.stem_of("ü" * 200).encode()) <= names.MAX_STEM_BYTES


def test_names_differing_only_in_case_or_form_are_one() -> None:
    assert names.key("Ordner/U\u0308ber.md") == names.key("ordner/\u00dcBER.md")


@pytest.mark.parametrize("bad", ["", "/a.md", "a//b.md", "../a.md", "a/./b.md", "a\\b.md", "a\0"])
def test_paths_that_leave_the_vault_are_refused(bad: str) -> None:
    assert names.parts(bad) is None


def test_hidden_and_conflict_files_are_no_vault_files() -> None:
    assert names.parts(".obsidian/app.json") is None
    assert names.parts("a/.trash/b.md") is None
    assert names.parts("a/b.md") == ["a", "b.md"]


NOTE = """---
aliases:
  - Handbuch
# ein Kommentar
tags:
- projekt/nord
- "Zwei Wörter"
status: in Arbeit
date: 2026-12-25
---
# Text
"""


def test_a_note_is_read_into_what_the_app_leads_and_the_rest() -> None:
    note = notes.read_note(NOTE, "Notiz")
    assert note.tags == ["projekt/nord", "Zwei Wörter"]
    assert not note.draft and not note.no_ai and note.title is None
    assert note.body == "# Text\n"
    assert note.properties == (
        "aliases:\n  - Handbuch\n# ein Kommentar\nstatus: in Arbeit\ndate: 2026-12-25"
    )


def test_what_the_app_leads_is_read_back() -> None:
    note = notes.Note(
        title="Was ist das?",
        draft=True,
        no_ai=True,
        tags=["a", "2024"],
        properties="x: 1",
        body="B",
    )
    assert notes.read_note(notes.write_note(note), "Was ist das") == note


@pytest.mark.parametrize(
    "front",
    [
        'title: "Ein anderer Titel"',  # not what the file name came from
        "status: published",
        "broken: [a, b\nmore: : :",
        "tags: {a: b}",
        "Ein Schlüssel mit Leerzeichen: ja",
        "text: |\n  tags: nicht hier\n  title: auch nicht",
    ],
)
def test_foreign_properties_keep_every_byte(front: str) -> None:
    note = notes.read_note(f"---\n{front}\n---\nText", "Notiz")
    assert note.properties == front and note.tags == [] and note.title is None
    assert notes.write_note(note) == f"---\n{front}\n---\nText"


@pytest.mark.parametrize(
    "body", ["---\nkein Schlüssel\n---\nText", "---\na: b\n---\nText", "---\n", ""]
)
def test_a_page_that_begins_with_a_rule_stays_text(body: str) -> None:
    note = notes.Note(body=body)
    assert notes.read_note(notes.write_note(note), "Notiz") == note


def test_tags_written_as_words() -> None:
    assert notes.read_note("---\ntags: a, b\n---\n", "N").tags == ["a", "b"]
    assert notes.read_note("---\ntags: [a, 'b c']\n---\n", "N").tags == ["a", "b c"]
    assert notes.read_note("---\r\ntags:\r\n  - a\r\n---\r\nx\r\n", "N") == notes.Note(
        tags=["a"], body="x\n"
    )


def test_inline_tags_are_found_outside_code_only() -> None:
    text = "#eins und #zwei/drei, #2024 a#nein [x](#nein)\n`#nein`\n```\n#nein\n```\n# Titel\n#Über"
    assert notes.inline_tags(text) == ["eins", "zwei/drei", "Über"]


def test_a_tag_spelled_for_obsidian() -> None:
    assert notes.vault_tag("Zwei Wörter, neu!") == "Zwei-Wörter-neu"


def test_properties_for_the_page() -> None:
    shown = notes.listed("aliases: [A, B]\ndate: 2026-12-25\nleer:\nfertig: true\nnetz: {a: 1}")
    assert shown == [
        ("aliases", ["A", "B"]),
        ("date", ["2026-12-25"]),
        ("leer", []),
        ("fertig", ["true"]),
        ("netz", ['{"a": 1}']),
    ]


@pytest.mark.parametrize(
    "bad", ["a: [b", "a: &x [1]\nb: *x", "[" * 15_000, "nur Text", "a: " + "9" * 5000]
)
def test_properties_that_do_not_read_are_none(bad: str) -> None:
    assert notes.listed(bad) is None


FILES = links.Files(
    {
        "Bilder/Foto 1.png": FileRef(IMAGE, "Foto 1.png", image=True),
        "Anhang/a.pdf": FileRef(PDF, "a.pdf", image=False),
    }
)

SPELLED = [
    ("![[Foto 1.png]]", f"![Foto 1.png](/api/attachments/{IMAGE})"),
    ("![[Foto 1.png|300]]", f"![300](/api/attachments/{IMAGE})"),
    ("![[Foto 1.png|Ein Hund|300x200]]", f"![Ein Hund|300x200](/api/attachments/{IMAGE})"),
    ("| ![[Foto 1.png\\|50]] | b |", f"| ![50](/api/attachments/{IMAGE}) | b |"),
    ("[[a.pdf]]", f"[a.pdf](/api/attachments/{PDF})"),
    ("[[a.pdf#page=3|Seite 3]]", f"[Seite 3](/api/attachments/{PDF}#page=3)"),
    ("![[a.pdf]]", f'[a.pdf](/api/attachments/{PDF} "embed")'),
]


@pytest.mark.parametrize(("vault", "app"), SPELLED)
def test_files_are_linked_both_ways(vault: str, app: str) -> None:
    assert links.from_vault(vault, FILES, "Ordner") == app
    assert links.to_vault(app, FILES) == vault


@pytest.mark.parametrize(
    "text",
    [
        "`![[Foto 1.png]]`",
        "```\n![[Foto 1.png]]\n```",
        "> ~~~\n> [[a.pdf]]\n> ~~~",
        "![[Andere Notiz]] und [[Seite#Teil|Alias]]",
        "![[fehlt.png]]",
        "\\[[a.pdf]]",
        "[x](https://example.org/a.pdf) [y](#a.pdf) [z](/api/attachments/a.pdf)",
    ],
)
def test_what_is_no_file_stays_as_written(text: str) -> None:
    assert links.from_vault(text, FILES, "") == text


@pytest.mark.parametrize(
    "written",
    ["![Hund](../Bilder/Foto%201.png)", "![Hund](<Bilder/Foto 1.png>)", "![Hund](Foto%201.png)"],
)
def test_markdown_links_to_files_are_found(written: str) -> None:
    assert links.from_vault(written, FILES, "Ordner") == f"![Hund](/api/attachments/{IMAGE})"


def test_a_name_twice_is_told_apart_by_its_path() -> None:
    two = links.Files(
        {
            "a/x.png": FileRef(IMAGE, "x.png", image=True),
            "b/x.png": FileRef(PDF, "x.png", image=True),
        }
    )
    assert links.to_vault(f"![x.png](/api/attachments/{PDF})", two) == "![[b/x.png]]"
    assert links.from_vault("![[x.png]]", two, "b") == f"![x.png](/api/attachments/{PDF})"
    assert links.from_vault("![[x.png]]", two, "") == f"![x.png](/api/attachments/{IMAGE})"


def test_text_a_wiki_link_cannot_hold_becomes_a_markdown_link() -> None:
    app = f"![a \\[b\\] c](/api/attachments/{IMAGE})"
    vault = links.to_vault(app, FILES)
    assert vault == "![a \\[b\\] c](Bilder/Foto%201.png)"
    assert links.from_vault(vault, FILES, "x/y") == app


def test_a_page_whose_file_is_named_otherwise_is_linked_by_the_file() -> None:
    renamed = {names.key("Was ist das?"): "Was ist das"}
    assert links.to_vault("[[Was ist das?]]", FILES, renamed) == "[[Was ist das|Was ist das?]]"
    assert links.to_vault("[[Was ist das?|so]]", FILES, renamed) == "[[Was ist das|so]]"
    assert links.to_vault("`[[Was ist das?]]`", FILES, renamed) == "`[[Was ist das?]]`"


def test_wiki_links_lose_what_the_live_editor_escapes() -> None:
    app = "[[Seite\\|Ein Alias]] [[\\_index#Teil \\*]] ![[A\\_b]]"
    assert links.to_vault(app, FILES) == "[[Seite|Ein Alias]] [[_index#Teil *]] ![[A_b]]"
    table = "| a | b |\n|---|---|\n| [[Seite\\|Alias]] | [[x\\_y]] |"
    assert links.to_vault(table, FILES) == table.replace("x\\_y", "x_y")
    bare = "a | b\n---|---\nx | [[Seite\\|Alias]] und [[y\\|z]]"
    assert links.to_vault(bare, FILES) == bare
    assert links.to_vault("`[[a\\_b]]`", FILES) == "`[[a\\_b]]`"


def test_links_to_pages_by_id_become_links_to_their_notes() -> None:
    pages = {IMAGE: "Projekte/Plan", PDF: "Kranich"}
    one, two = f"/go/page/{IMAGE}", f"/go/page/{PDF}"
    assert links.to_vault(f"[der Plan]({one})", FILES, pages=pages) == "[[Projekte/Plan|der Plan]]"
    assert links.to_vault(f"[Plan]({one})", FILES, pages=pages) == "[[Projekte/Plan|Plan]]"
    assert links.to_vault(f"[Kranich]({two})", FILES, pages=pages) == "[[Kranich]]"
    assert links.to_vault(f"[a \\[b\\]]({one})", FILES, pages=pages) == (
        "[a \\[b\\]](Projekte/Plan.md)"
    )
    row = f"| [so]({one}) |"
    assert links.to_vault(row, FILES, pages=pages) == "| [[Projekte/Plan\\|so]] |"
    for other in (f"[x](/go/page/{uuid.uuid4()})", f"`[x]({one})`", f"![x]({one})"):
        assert links.to_vault(other, FILES, pages=pages) == other


def test_the_files_a_note_names() -> None:
    text = "![[Foto 1.png]] `[[a.pdf]]`"
    assert links.named(text, FILES, "") == {IMAGE}


def test_long_text_is_read_in_linear_time() -> None:
    hostile = "`" * 50_000 + "[[" * 50_000 + "![" * 50_000 + "#" * 50_000 + "` ``" * 20_000
    assert links.from_vault(hostile, FILES, "") == hostile
    assert notes.inline_tags(hostile) == []


def test_yaml_escapes_no_database_takes_are_left_out() -> None:
    text = '---\ntitle: "a\\0 b"\ntags: ["x\\0y", "\\ud800z"]\nkey: "v\\0"\n---\n'
    note = notes.read_note(text, "a b")
    assert (note.tags, notes.listed(note.properties)) == (
        ["xy", "z"],
        [("title", ["a b"]), ("key", ["v"])],
    )
    assert note.title is None
