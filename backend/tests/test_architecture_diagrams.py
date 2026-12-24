"""The architecture diagrams of the documentation (plan Schlusspaket, Task 10, S8): each
of the seven has its Archify source, an SVG and a PNG; every SVG is well-formed and holds
no script, no foreignObject, no event attribute and no outside address; each is shown in
a document of each language with alternative text (English and German, plan zweisprachige
Doku, decision 5). There is one set of pictures, labelled in English (Jan, 18 Dec 2026)."""

import json
import re
import struct
import xml.etree.ElementTree as ET  # noqa: S405 - our own committed files, not input
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "docs" / "architecture"
DIAGRAMS = {
    "overview": "architecture",
    "layers": "architecture",
    "docker-server": "architecture",
    "cluster": "architecture",
    "agent-run": "sequence",
    "integrations": "dataflow",
    "backup": "lifecycle",
}
TOOL = "https://github.com/tt-a1i/archify"
TOOL_COMMIT = "694919b8b402137380e97b4f65f0f9ae244cf622"
GERMAN_ONLY = ("STECKBRIEF.md", "RELEASE-")
ENGLISH_DOCUMENTS = (
    ROOT / "README.md",
    *sorted(path for path in (ROOT / "docs").glob("*.md") if not path.name.startswith(GERMAN_ONLY)),
    ROOT / "docs" / "architecture" / "README.md",
)
GERMAN_DOCUMENTS = (
    ROOT / "README.de.md",
    *sorted((ROOT / "docs" / "de").glob("*.md")),
    *sorted(path for path in (ROOT / "docs").glob("*.md") if path.name.startswith(GERMAN_ONLY)),
    ROOT / "docs" / "de" / "architektur" / "README.md",
)
LANGUAGES = pytest.mark.parametrize(
    "documents", [ENGLISH_DOCUMENTS, GERMAN_DOCUMENTS], ids=["en", "de"]
)
READMES = (
    ROOT / "docs" / "architecture" / "README.md",
    ROOT / "docs" / "de" / "architektur" / "README.md",
)
# A namespace declaration, also inside a data: URI of the CSS (`xmlns='…'`).
NAMESPACE = re.compile(r"""xmlns(?::[\w-]+)?=(["'])http://www\.w3\.org/[^"']*\1""")
XML_COMMENT = re.compile(r"<!--.*?-->", re.S)
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
# Archify writes the licence notices of its code, fonts and marks into <metadata>.
NOTICES = re.compile(r"<metadata\b[^>]*>.*?</metadata>", re.S)
REFERENCE = re.compile(r"""url\(\s*["']?([^"')\s]*)""")
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")


def _svg(name: str) -> str:
    return (FOLDER / f"{name}.svg").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", sorted(DIAGRAMS))
def test_each_diagram_has_its_source_and_both_images(name: str) -> None:
    source = json.loads((FOLDER / "src" / f"{name}.json").read_text(encoding="utf-8"))
    assert source["diagram_type"] == DIAGRAMS[name]
    assert source["meta"]["locale"] == "en"
    png = (FOLDER / f"{name}.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, _ = struct.unpack(">II", png[16:24])
    assert width <= 1600
    assert not (FOLDER / f"{name}.html").exists()  # no HTML in the repository


@pytest.mark.parametrize("name", sorted(DIAGRAMS))
def test_each_svg_is_inert(name: str) -> None:
    text = _svg(name)
    root = ET.fromstring(text)  # noqa: S314 - well-formed, our own file
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.get("lang") == "en"
    assert "<script" not in text.lower()
    assert "foreignobject" not in text.lower()
    for element in root.iter():
        events = [key for key in element.attrib if key.lower().startswith("on")]
        assert not events, f"{name}: {element.tag} carries {events}"
        for key, value in element.attrib.items():
            if key.endswith("href"):
                assert value.startswith(("#", "data:")), f"{name}: links to {value}"
    # The comments and the <metadata> carry the licence notices of the embedded font
    # and of Archify, which name their sources as text; nothing else may name an
    # address, and every url() of the styles is a fragment or data.
    live = NAMESPACE.sub("", CSS_COMMENT.sub("", NOTICES.sub("", XML_COMMENT.sub("", text))))
    assert not re.findall(r"https?://", live), f"{name}: an outside address"
    for target in REFERENCE.findall(live):
        assert target.startswith(("#", "data:")), f"{name}: url({target})"
    assert "@import" not in live


@LANGUAGES
def test_each_diagram_is_shown_with_alternative_text(documents: tuple[Path, ...]) -> None:
    shown: dict[str, list[str]] = {}
    for document in documents:
        for alt, target in IMAGE.findall(document.read_text(encoding="utf-8")):
            if match := re.search(r"architecture/([\w-]+)\.(?:svg|png)$", target):
                shown.setdefault(match.group(1), []).append(alt.strip())
    for name in DIAGRAMS:
        assert shown.get(name), f"{name} is shown in no document"
        assert all(len(alt) >= 20 for alt in shown[name]), f"{name}: alt text too short"


def test_the_tool_and_its_commit_are_named() -> None:
    texts = [path.read_text(encoding="utf-8") for path in (*READMES, ROOT / "NOTICE")]
    for text in texts:
        assert TOOL in text
        assert TOOL_COMMIT in text
