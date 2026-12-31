"""Check the shipped skill library (plan Schlusspaket Task 5, decisions 11 to 13).

    uv run python scripts/check_skill_library.py

No network: it reads `app/skill_library` only. Exit code 1 prints one line per problem:
the manifest's source pinned, at most 40 skills of known categories (at most 6 each)
from Anthropic's own plugin folders (never `partner-built/`), each a valid skill here
whose head keeps only `name`, `description`, `license` and `metadata`, its folder,
head and manifest name alike, its hash right, no placeholder, connector note, command
argument, link to a side file, connected-tools banner or web search left, its head's
`metadata` the manifest's source, commit and path, a closing comment naming where it
comes from, that it was modified and the library's LICENSE and NOTICE by their place,
named in `NOTICE`; beside each its German translation (`SKILL.de.md`) under the same
rules, `language: de` in its head, with the English file's outline and translated from
that very file (`german.translated_from`); beside them the Apache License 2.0 of the
source's plugin folders, word for word (`LICENSE_SHA256`);
titles and summaries in German and English.
"""

import hashlib
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from app.modules.skills.format import FILENAME, SkillFormatError, parse_skill_md
from app.skill_library import GERMAN, ROOT
from scripts.skill_library_german import differences

MAX_SKILLS = 40
MAX_PER_CATEGORY = 6
CATEGORIES = frozenset(
    {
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
    }
)
# Anthropic's own plugin folders; never partner-built/ (other licences, brands) nor the
# four that mean nothing without their connectors (decision 11).
SOURCE_FOLDERS = frozenset(
    {
        "customer-support",
        "data",
        "design",
        "engineering",
        "finance",
        "human-resources",
        "legal",
        "marketing",
        "operations",
        "product-management",
        "productivity",
        "sales",
        "small-business",
    }
)
REPOSITORY = "https://github.com/anthropics/knowledge-work-plugins"
LICENSE_ID = "Apache-2.0"
HEAD_KEPT = frozenset({"license", "metadata"})
MODIFIED = "modified for to-herd-cats-ai"
TRANSLATED = "translated into German"
HOME = "backend/app/skill_library"
# SHA-256 of the plugin folders' LICENSE (product-management/LICENSE at the pinned
# commit) with its whitespace collapsed to single spaces: the Apache License 2.0 with
# its appendix and nothing after it (review RW1-2, RW1-6).
LICENSE_SHA256 = "0ffddef9e48f8a09aed5caf2d44f7ba1c1be2d9b8e0a6f693b1635b2d5566645"
TEXT_LIMITS = {"title": 80, "summary": 200}
LANGUAGES = ("de", "en")

_HEX = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_PATH = re.compile(r"([a-z0-9-]+)/skills/([a-z0-9-]+)/SKILL\.md")
_LEFT = {
    "a connector placeholder (~~)": re.compile(r"~~"),
    "a note on CONNECTORS.md": re.compile(r"CONNECTORS\.md"),
    "a link to a side file": re.compile(r"\]\((?!https?://|#|mailto:)[^)\s]+\)"),
    "a command argument": re.compile(r"\$ARGUMENTS|@\$\d"),
    "a slash command": re.compile(r"(?<![\w/.])/[a-z]+(?:-[a-z]+)*\b"),
    "another assistant's name": re.compile(r"\bClaude\b"),
    "a local settings file": re.compile(r"local settings"),
    "a connected-tools banner": re.compile(r"SUPERCHARGED|STANDALONE \(always works\)"),
    "a web search": re.compile(r"Via web search"),
}
_COMMENT = re.compile(r"<!--(.*?)-->\s*\Z", re.S)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None


def _source(manifest: dict[str, Any]) -> list[str]:
    source = manifest.get("source")
    if not isinstance(source, dict):
        return ["manifest.yaml: source missing"]
    found = []
    if source.get("repository") != REPOSITORY:
        found.append("manifest.yaml: source.repository is not knowledge-work-plugins")
    if not _COMMIT.fullmatch(str(source.get("commit", ""))):
        found.append("manifest.yaml: source.commit is no pinned commit")
    if source.get("license") != LICENSE_ID:
        found.append(f"manifest.yaml: source.license is not {LICENSE_ID}")
    return found


def _texts(where: str, entry: dict[str, Any]) -> list[str]:
    found = []
    for field, limit in TEXT_LIMITS.items():
        value = entry.get(field)
        texts = value if isinstance(value, dict) else {}
        for language in LANGUAGES:
            text = texts.get(language)
            if not isinstance(text, str) or not 1 <= len(text.strip()) <= limit:
                found.append(f"{where}: {field}.{language} missing or over {limit}")
    return found


def _head(text: str) -> dict[str, Any]:
    _, _, rest = text.partition("---\n")
    block, _, _ = rest.partition("\n---\n")
    loaded = yaml.safe_load(block)
    return loaded if isinstance(loaded, dict) else {}


def _file(
    where: str, path: Path, entry: dict[str, Any], commit: str, language: str = "en"
) -> list[str]:
    text = path.read_text(encoding="utf-8")
    try:
        parsed = parse_skill_md(text)
    except SkillFormatError as error:
        return [f"{where}: invalid skill ({error.reason})"]
    found = []
    if parsed.name != entry["name"]:
        found.append(f"{where}: its head names {parsed.name}")
    for key in sorted(set(parsed.ignored) - HEAD_KEPT):
        found.append(f"{where}: head keeps {key}")
    head = _head(text)
    if head.get("license") != LICENSE_ID:
        found.append(f"{where}: head license is not {LICENSE_ID}")
    source = {"source": REPOSITORY, "commit": commit, "path": entry.get("path")}
    if language == "de":
        source["language"] = "de"
    if head.get("metadata") != source:
        found.append(f"{where}: head metadata is not the manifest's source, commit and path")
    for what, pattern in _LEFT.items():
        if pattern.search(parsed.content):
            found.append(f"{where}: {what} left in the text")
    comment = _COMMENT.search(text)
    words = (
        REPOSITORY,
        commit,
        str(entry.get("path")),
        MODIFIED,
        f"{HOME}/LICENSE",
        f"{HOME}/NOTICE",
        *([TRANSLATED] if language == "de" else []),
    )
    if comment is None or not all(word in comment.group(1) for word in words):
        found.append(f"{where}: no origin comment naming source, commit, path, change")
    hashes = entry.get("german") if language == "de" else entry
    if not isinstance(hashes, dict) or hashes.get("sha256") != sha256_of(path):
        found.append(f"{where}: sha256 differs from the manifest")
    return found


def _german(where: str, path: Path, entry: dict[str, Any], commit: str) -> list[str]:
    """The translation beside the English file at `path`."""
    german = path.with_name(GERMAN)
    where = f"{where}/{GERMAN}"
    if not german.is_file():
        return [f"{where}: no German version"]
    found = _file(where, german, entry, commit, "de")
    noted = entry.get("german")
    if not isinstance(noted, dict) or noted.get("translated_from") != entry.get("sha256"):
        found.append(f"{where}: not translated from today's English file")
    try:
        english, translated = (
            parse_skill_md(file.read_text(encoding="utf-8")) for file in (path, german)
        )
    except SkillFormatError:
        return found  # said by _file
    return found + [f"{where}: {line}" for line in differences(english.content, translated.content)]


def _entry(entry: Any, commit: str, root: Path, notice: str) -> list[str]:
    if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
        return ["manifest.yaml: a skill without a name"]
    name = entry["name"]
    where = f"skills/{name}"
    found = _texts(where, entry)
    if entry.get("category") not in CATEGORIES:
        found.append(f"{where}: category {entry.get('category')} unknown")
    path_text = str(entry.get("path", ""))
    match = _PATH.fullmatch(path_text)
    if match is None or match.group(1) not in SOURCE_FOLDERS:
        found.append(f"{where}: path {path_text} is not in an allowed plugin folder")
    if not _HEX.fullmatch(str(entry.get("upstream_sha256", ""))):
        found.append(f"{where}: upstream_sha256 invalid")
    if path_text not in notice or f"skills/{name}/{FILENAME}" not in notice:
        found.append(f"NOTICE does not name {path_text} for {where}")
    if f"skills/{name}/{GERMAN}" not in notice:
        found.append(f"NOTICE does not name {where}/{GERMAN}")
    path = root / "skills" / name / FILENAME
    if not path.is_file():
        return [*found, f"{where}: listed but missing"]
    return found + _file(where, path, entry, commit) + _german(where, path, entry, commit)


def _folders(root: Path, names: set[str]) -> list[str]:
    found = []
    folder = root / "skills"
    for child in sorted(folder.iterdir()) if folder.is_dir() else []:
        if child.name == "__pycache__":
            continue
        if child.name not in names:
            found.append(f"skills/{child.name}: not in the manifest")
            continue
        for item in sorted(child.rglob("*")):
            if item.name not in (FILENAME, GERMAN):
                found.append(f"{item.relative_to(root).as_posix()}: a side file")
    return found


def _licence(root: Path) -> list[str]:
    path = root / "LICENSE"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    words = " ".join(text.split())
    if hashlib.sha256(words.encode("utf-8")).hexdigest() != LICENSE_SHA256:
        return ["LICENSE is not the Apache License 2.0 of the source's plugin folders"]
    return []


def problems(root: Path = ROOT) -> list[str]:
    """Every problem of the library at `root`, one line each; empty when all holds."""
    manifest = _load(root / "manifest.yaml")
    if not isinstance(manifest, dict) or not isinstance(manifest.get("skills"), list):
        return ["manifest.yaml: unreadable or without skills"]
    found = _source(manifest) + _licence(root)
    commit = str((manifest.get("source") or {}).get("commit", ""))
    notice_path = root / "NOTICE"
    notice = notice_path.read_text(encoding="utf-8") if notice_path.is_file() else ""
    skills: list[Any] = manifest["skills"]
    if len(skills) > MAX_SKILLS:
        found.append(f"manifest.yaml: more than {MAX_SKILLS} skills ({len(skills)})")
    names = Counter(e.get("name") for e in skills if isinstance(e, dict))
    found += [f"manifest.yaml: {name} listed twice" for name, n in names.items() if n > 1]
    categories = Counter(e.get("category") for e in skills if isinstance(e, dict))
    for category, count in sorted(categories.items(), key=str):
        if count > MAX_PER_CATEGORY:
            found.append(f"manifest.yaml: more than {MAX_PER_CATEGORY} skills in {category}")
    for entry in skills:
        found += _entry(entry, commit, root, notice)
    return found + _folders(root, {str(name) for name in names})


def main() -> int:
    found = problems()
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
