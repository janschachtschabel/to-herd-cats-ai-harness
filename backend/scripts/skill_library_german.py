"""Seal the German versions of the shipped skill library (development time only; spec
`2026-12-30-beispieldaten-und-deutsche-skills-design.md`).

    uv run python -m scripts.skill_library_german --structure [NAME ...]
    uv run python -m scripts.skill_library_german --seal NAME [NAME ...]

`skills/<name>/SKILL.de.md` is written by hand: a translation of the shipped English
`SKILL.md` beside it, heading for heading. `--structure` compares the two texts' outline
(`outline`: heading levels, code fences, table rows) and prints what differs. `--seal`
rewrites the file's head and closing comment (name, licence, source, `language: de`,
that it was translated) and notes two hashes in the manifest: `german.sha256` of the file
and `german.translated_from`, the English file's `sha256` it was translated from;
the library's NOTICE is written anew. Name
only skills whose German text was held against today's English one: a later change of the
English file makes `check_skill_library.py` ask for its translation anew.
"""

import argparse
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

from app.modules.skills.format import parse_skill_md
from app.skill_library import GERMAN, MANIFEST, ROOT, SKILLS
from scripts.skill_library_adapt import notice

HOME = "backend/app/skill_library"
LICENSE_ID = "Apache-2.0"
_COMMENT = re.compile(r"\n*<!--(?:(?!-->).)*-->\s*\Z", re.S)
_FENCE = re.compile(r"^\s*(?:```|~~~)")
_HEADING = re.compile(r"^(#{1,6}) ")


def outline(content: str) -> dict[str, object]:
    """What a translation keeps: the heading levels in order, the code fences and the
    table rows (outside fences)."""
    levels: list[int] = []
    counts: Counter[str] = Counter()
    fenced = False
    for line in content.splitlines():
        if _FENCE.match(line):
            fenced = not fenced
            counts["fences"] += 1
        elif not fenced and (heading := _HEADING.match(line)):
            levels.append(len(heading.group(1)))
        elif not fenced and line.lstrip().startswith("|"):
            counts["table rows"] += 1
    return {"headings": levels, "fences": counts["fences"], "table rows": counts["table rows"]}


def differences(english: str, german: str) -> list[str]:
    """How the outline of a German text departs from the English one, in words."""
    ours, theirs = outline(german), outline(english)
    return [
        f"{key}: {ours[key]}, English {theirs[key]}" for key in theirs if ours[key] != theirs[key]
    ]


def sealed(text: str, *, name: str, path: str, repository: str, commit: str) -> str:
    """The German file with its head and closing comment as every shipped file has them."""
    parsed = parse_skill_md(text)
    head = {
        "name": name,
        "description": parsed.description,
        "license": LICENSE_ID,
        "metadata": {"source": repository, "commit": commit, "path": path, "language": "de"},
    }
    dumped = yaml.safe_dump(head, allow_unicode=True, sort_keys=False, width=10_000)
    body = _COMMENT.sub("", parsed.content).strip("\n")
    comment = (
        f"<!-- Source: {repository} at commit {commit}, {path}.\n"
        f"     Licensed under the Apache License 2.0 ({HOME}/LICENSE of to-herd-cats-ai);\n"
        f"     translated into German and modified for to-herd-cats-ai (see {HOME}/NOTICE). -->\n"
    )
    return f"---\n{dumped}---\n\n{body}\n\n{comment}"


def _seal(names: list[str]) -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    source = manifest["source"]
    for entry in manifest["skills"]:
        if entry["name"] not in names:
            continue
        file = SKILLS / entry["name"] / GERMAN
        text = sealed(
            file.read_text(encoding="utf-8"),
            name=entry["name"],
            path=entry["path"],
            repository=source["repository"],
            commit=source["commit"],
        )
        file.write_text(text, encoding="utf-8")
        entry["german"] = {
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "translated_from": entry["sha256"],
        }
    dumped = yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False, width=10_000)
    MANIFEST.write_text(dumped, encoding="utf-8")
    (ROOT / "NOTICE").write_text(notice(manifest), encoding="utf-8")


def _structure(names: list[str]) -> list[str]:
    found = []
    for name in names:
        file: Path = SKILLS / name / GERMAN
        if not file.is_file():
            found.append(f"{name}: no {GERMAN}")
            continue
        english = parse_skill_md((SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
        german = parse_skill_md(file.read_text(encoding="utf-8"))
        found += [f"{name}: {line}" for line in differences(english.content, german.content)]
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--structure", action="store_true")
    what.add_argument("--seal", action="store_true")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args(argv)
    known = sorted(path.name for path in SKILLS.iterdir() if path.is_dir())
    unknown = set(args.names) - set(known)
    if unknown or (args.seal and not args.names):
        parser.error(f"name shipped skills ({', '.join(sorted(unknown)) or 'none named'})")
    found = _structure(args.names or known)
    for line in found:
        print(line)
    if found:
        return 1
    if args.seal:
        _seal(args.names)
    return 0


if __name__ == "__main__":
    sys.exit(main())
