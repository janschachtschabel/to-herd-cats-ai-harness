"""The shipped skill library, read (plan Schlusspaket Task 6, decisions 12 and 13).

Pure: `app/skill_library/manifest.yaml` and each listed `SKILL.md` are read once per
process (`library()`), parsed with the format's own reader, and kept unchanged. The
texts stay English (instructions to a model); titles and summaries come in German
and English for the interface. Nothing here writes: adopting is `library_adoption.py`.
"""

import functools
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.modules.skills.format import FILENAME, parse_skill_md
from app.skill_library import MANIFEST, SKILLS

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
class Entry:
    name: str
    category: str
    title: dict[str, str]
    summary: dict[str, str]
    description: str
    content: str
    source_path: str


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


def read(manifest: Path, skills: Path) -> Library:
    """The library at these paths (a broken file raises: CI's checker keeps it whole)."""
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    raw = data["source"]
    source = Source(str(raw["repository"]), str(raw["commit"]), str(raw["license"]))
    entries = []
    for item in data["skills"]:
        name = str(item["name"])
        parsed = parse_skill_md((skills / name / FILENAME).read_text(encoding="utf-8"))
        entries.append(
            Entry(
                name=name,
                category=str(item["category"]),
                title=_texts(item["title"]),
                summary=_texts(item["summary"]),
                description=parsed.description,
                content=parsed.content,
                source_path=str(item["path"]),
            )
        )
    return Library(source, tuple(entries))


@functools.cache
def library() -> Library:
    """The shipped library, read on first use."""
    return read(MANIFEST, SKILLS)
