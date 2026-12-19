"""Every relative link and `#anchor` in README.md and the documents beside it points to
a file or heading that exists, and every image it shows exists (plan Schlusspaket,
Task 9). Anchors follow GitHub's rule for headings."""

import re
import unicodedata
from collections import Counter
from functools import cache
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
# Both languages (plan zweisprachige Doku): English at the English names, German in
# README.de.md and docs/de/.
DOCS = (
    ROOT / "README.md",
    ROOT / "README.de.md",
    *sorted((ROOT / "docs").glob("*.md")),
    *sorted((ROOT / "docs" / "de").glob("*.md")),
    ROOT / "docs" / "architecture" / "README.md",
    ROOT / "docs" / "de" / "architektur" / "README.md",
    ROOT / "deploy" / "compose" / "README.md",
    ROOT / "deploy" / "helm" / "to-herd-cats-ai" / "README.md",
    ROOT / "deploy" / "helm" / "to-herd-cats-ai" / "README.de.md",
)
# [text](target) and ![alt](target), the target up to a space or the closing bracket.
LINK = re.compile(r"(!?)\[(?:[^\]\\]|\\.)*\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT = re.compile(r"<a\s+(?:id|name)=\"([^\"]+)\"")


def _prose(path: Path) -> list[str]:
    """The lines outside fenced code blocks."""
    lines, inside = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line.lstrip()):
            inside = not inside
            continue
        if not inside:
            lines.append(line)
    return lines


def _slug(heading: str) -> str:
    text = re.sub(r"<[^>]+>", "", heading)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # a link's text only
    text = unicodedata.normalize("NFC", text.lower())
    text = "".join(c for c in text if c.isalnum() or c in " -_")
    return text.replace(" ", "-")


@cache
def _anchors(path: Path) -> frozenset[str]:
    seen: Counter[str] = Counter()
    anchors: set[str] = set()
    for line in _prose(path):
        anchors |= set(EXPLICIT.findall(line))
        if match := HEADING.match(line):
            slug = _slug(match.group(2))
            anchors.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
            seen[slug] += 1
    return frozenset(anchors)


def _links(path: Path) -> list[tuple[bool, str]]:
    found = []
    for line in _prose(path):
        line = re.sub(r"`[^`]*`", "", line)  # code spans hold no links
        found += [(bang == "!", target) for bang, target in LINK.findall(line)]
    return found


def _broken(path: Path) -> list[str]:
    broken = []
    for image, target in _links(path):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target):  # https:, mailto: …
            assert not image, f"{path.name}: an image from outside, {target}"
            continue
        file_part, _, anchor = target.partition("#")
        linked = (path.parent / unquote(file_part)).resolve() if file_part else path
        if not linked.exists():
            broken.append(f"{target} (no such file)")
        elif anchor and linked.suffix == ".md" and unquote(anchor) not in _anchors(linked):
            broken.append(f"{target} (no such heading)")
    return broken


def test_every_document_checked_exists() -> None:
    missing = [str(path.relative_to(ROOT)) for path in DOCS if not path.exists()]
    assert not missing, missing


def test_every_link_and_anchor_in_the_documents_resolves() -> None:
    problems = {
        str(path.relative_to(ROOT)): broken
        for path in DOCS
        if path.exists() and (broken := _broken(path))
    }
    assert not problems, problems


def test_the_slug_rule_matches_github() -> None:
    assert _slug("Kubernetes mit Helm") == "kubernetes-mit-helm"
    assert _slug("Nachschlagen: die Regeln im Einzelnen") == "nachschlagen-die-regeln-im-einzelnen"
    assert _slug("Gemessen: Lasttest mit 200 Personen (M9)") == (
        "gemessen-lasttest-mit-200-personen-m9"
    )
    assert _slug("`HERD_ROLE` und Größe") == "herd_role-und-größe"
