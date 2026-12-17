"""The architecture diagrams of the documentation (plan Schlusspaket, Task 10, S8): each
of the seven has its Archify source, an SVG and a PNG; every SVG is well-formed and holds
no script, no foreignObject, no event attribute and no outside address; each is shown in
a document with alternative text."""

import json
import re
import struct
import xml.etree.ElementTree as ET  # noqa: S405 - our own committed files, not input
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "docs" / "architektur"
DIAGRAMS = {
    "ueberblick": "architecture",
    "schichten": "architecture",
    "hostinger": "architecture",
    "cluster": "architecture",
    "agentenlauf": "sequence",
    "integrationen": "dataflow",
    "sicherung": "lifecycle",
}
TOOL = "https://github.com/tt-a1i/archify"
TOOL_COMMIT = "694919b8b402137380e97b4f65f0f9ae244cf622"
DOCUMENTS = (ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")))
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
    assert source["meta"]["locale"] == "de"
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
    assert root.get("lang") == "de"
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


def test_each_diagram_is_shown_with_alternative_text() -> None:
    shown: dict[str, list[str]] = {}
    for document in DOCUMENTS:
        for alt, target in IMAGE.findall(document.read_text(encoding="utf-8")):
            if match := re.search(r"architektur/(\w+)\.(?:svg|png)$", target):
                shown.setdefault(match.group(1), []).append(alt.strip())
    for name in DIAGRAMS:
        assert shown.get(name), f"{name} is shown in no document"
        assert all(len(alt) >= 20 for alt in shown[name]), f"{name}: alt text too short"


def test_the_tool_and_its_commit_are_named() -> None:
    readme = (FOLDER / "README.md").read_text(encoding="utf-8")
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    for text in (readme, notice):
        assert TOOL in text
        assert TOOL_COMMIT in text
