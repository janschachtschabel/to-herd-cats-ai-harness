"""The shipped skill library, read (plan Schlusspaket Task 6, decisions 12 and 13).

Pure: `app/skill_library/manifest.yaml` and each listed `SKILL.md` are read once per
process (`library()`), parsed with the format's own reader, and kept unchanged. The
texts come in English and German (`SKILL.md`, `SKILL.de.md`), as titles and summaries
do; who adopts a skill picks the language. Nothing here writes: adopting is `library_adoption.py`.
"""

import functools
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

from app.modules.skills.format import FILENAME, parse_skill_md
from app.skill_library import GERMAN, MANIFEST, SKILLS

Language = Literal["en", "de"]
FILES: dict[Language, str] = {"en": FILENAME, "de": GERMAN}

CATEGORIES = (
    "product",
    "support",
    "marketing",
    "sales",
    "data",
    "people",
    "operations",
    "engineering",
    "design",
    "finance",
    "legal",
    "productivity",
)


@dataclass(frozen=True, slots=True)
class Source:
    repository: str
    commit: str
    license: str


@dataclass(frozen=True, slots=True)
class Text:
    """What becomes a skill, in one language."""

    description: str
    content: str


@dataclass(frozen=True, slots=True)
class Entry:
    name: str
    category: str
    title: dict[str, str]
    summary: dict[str, str]
    texts: dict[Language, Text]
    source_path: str

    def language_of(self, description: str, content: str) -> Language | None:
        """The language whose texts these are, unchanged; none: other texts."""
        given = Text(description, content)
        return next((lang for lang, text in self.texts.items() if text == given), None)


class Library:
    def __init__(self, source: Source, entries: tuple[Entry, ...]) -> None:
        self.source = source
        self._entries = tuple(sorted(entries, key=lambda e: e.name))
        self._by_name = {e.name: e for e in self._entries}

    def entries(self) -> tuple[Entry, ...]:
        """By name."""
        return self._entries

    def get(self, name: str) -> Entry | None:
        return self._by_name.get(name)


def _texts(value: Any) -> dict[str, str]:
    return {"de": str(value["de"]), "en": str(value["en"])}


def _text(path: Path) -> Text:
    parsed = parse_skill_md(path.read_text(encoding="utf-8"))
    return Text(parsed.description, parsed.content)


def read(manifest: Path, skills: Path) -> Library:
    """The library at these paths (a broken file raises: CI's checker keeps it whole)."""
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    raw = data["source"]
    source = Source(str(raw["repository"]), str(raw["commit"]), str(raw["license"]))
    entries = []
    for item in data["skills"]:
        name = str(item["name"])
        entries.append(
            Entry(
                name=name,
                category=str(item["category"]),
                title=_texts(item["title"]),
                summary=_texts(item["summary"]),
                texts={lang: _text(skills / name / file) for lang, file in FILES.items()},
                source_path=str(item["path"]),
            )
        )
    return Library(source, tuple(entries))


@functools.cache
def library() -> Library:
    """The shipped library, read on first use."""
    return read(MANIFEST, SKILLS)
