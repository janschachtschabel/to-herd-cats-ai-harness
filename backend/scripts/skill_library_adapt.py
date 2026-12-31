"""Derive the shipped skill library from a clone of knowledge-work-plugins (development
time only; plan Schlusspaket Task 5, decision 11).

    # into a new, empty folder outside the repository
    git clone https://github.com/anthropics/knowledge-work-plugins /tmp/ext5/kwp
    git -C /tmp/ext5/kwp checkout <commit>
    uv run python -I scripts/skill_library_adapt.py --from /tmp/ext5/kwp --commit <commit> [--check]

The clone is untrusted data: nothing in it is run, its files are only read as text
(and its `.git/HEAD` must name the commit, read as a file, never through git). For each
skill of `app/skill_library/manifest.yaml` (name, category, path, titles and summaries
are written by hand there) the source file is adapted mechanically, the same way every
time:

1. The head keeps `name` and `description`; it gains `license: Apache-2.0` and
   `metadata` (source, commit, path). Everything else (`argument-hint`,
   `user-invocable`, `allowed-tools`) goes: it means nothing here.
2. The note on `CONNECTORS.md` goes (that file is not shipped).
3. The `## Usage` section goes: it shows a slash command and its `$ARGUMENTS`; a skill
   here is loaded by name, never invoked as a command.
4. A first heading `# /<name> [- Title]` becomes `# <Title>` (the name in words when it
   has none); an example line starting with `/<name> ` loses that prefix.
5. Every connector placeholder `~~<category>` becomes the neutral words of
   `REPLACEMENTS` ("your project tracker"); after an article only the words.
6. "User runs `/<name>` or asks" becomes "The user asks"; the few sentences of
   `EDITS` that name a slash command, a local settings file, another assistant or a
   skill not shipped are reworded (each must occur exactly once, so a new commit that
   changed them fails loudly); `TITLES` names two headings the name spells badly.
7. A "How It Works" box loses its STANDALONE and SUPERCHARGED parts (`_BANNER`,
   `_STANDALONE`): they advertise the source product's connectors to a user; here the
   host's tools and grants decide what an agent reaches (review RW1-7).
8. A closing comment names repository, commit, path, the licence and the NOTICE by
   their place in to-herd-cats-ai (`backend/app/skill_library/`), so it holds wherever
   the file is adopted or exported (Apache-2.0 section 4 b; review RW1-5).

The library's `LICENSE` is the plugin folders' own Apache-2.0 text (`LICENSE_SOURCE`;
the source's root file carries stray lines after the appendix, review RW1-6).

A skill that still holds `~~`, a link to a side file or a command argument afterwards
is left out of the manifest by hand (`scripts/check_skill_library.py` refuses it). The
script writes each `skills/<name>/SKILL.md`, both hashes into the manifest and the
library's `NOTICE`; `--check` writes nothing and exits 1 when anything differs.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import Any

import yaml

LIBRARY = Path(__file__).resolve().parents[1] / "app" / "skill_library"
REPOSITORY = "https://github.com/anthropics/knowledge-work-plugins"
LICENSE_ID = "Apache-2.0"
HOME = "backend/app/skill_library"
LICENSE_SOURCE = "product-management/LICENSE"

# Connector categories of the source, as neutral words (decision 11).
REPLACEMENTS = {
    "knowledge base": "knowledge base",
    "project tracker": "project tracker",
    "chat": "chat",
    "HRIS": "HR system",
    "design tool": "design tool",
    "design": "design tool",
    "source control": "source control",
    "support platform": "support platform",
    "product analytics": "product analytics",
    "user feedback": "user feedback tool",
    "monitoring": "monitoring",
    "data warehouse": "data warehouse",
    "calendar": "calendar",
    "meeting transcription": "meeting transcription tool",
    "email marketing": "email marketing platform",
    "email": "email",
    "ITSM": "IT service management tool",
    "incident management": "incident management tool",
    "marketing automation": "marketing automation platform",
    "marketing analytics": "marketing analytics",
    "CRM": "CRM",
    "CLM": "contract management system",
    "ATS": "applicant tracking system",
    "compensation data": "compensation data",
    "cloud storage": "cloud storage",
    "e-signature": "e-signature tool",
    "procurement": "procurement system",
    "CI/CD": "CI/CD system",
    "SEO tools": "SEO tools",
    "erp": "ERP",
}
# Headings whose name in words would read badly.
TITLES = {"ux-copy": "UX Copy", "kb-article": "Knowledge Base Article"}
_GUIDES = "(shared by the user or found in your knowledge base)"
# Sentences that only make sense in the source's own product (step 6).
EDITS: dict[str, tuple[tuple[str, str], ...]] = {
    "architecture": (
        (
            "See the **system-design** skill for detailed frameworks on requirements "
            "gathering, scalability analysis, and trade-off evaluation.\n\n",
            "",
        ),
    ),
    "brand-review": (
        (
            "If a brand style guide is configured in local settings, use it automatically",
            f"If a brand style guide is available {_GUIDES}, use it",
        ),
    ),
    "compliance-check": (("This command assists", "This skill assists"),),
    "draft-content": (
        (
            "If the user has a brand voice configured in their local settings file, apply "
            "it automatically. Inform the user that brand voice settings are being applied.",
            f"If brand voice guidelines are available {_GUIDES}, apply them. Tell the "
            "user which guidelines are being applied.",
        ),
    ),
    "ticket-triage": (
        (
            "I can package it with /customer-escalation.",
            "I can package it with the **customer-escalation** skill.",
        ),
    ),
    "validate-data": (("Run /validate-data before", "Run this validation before"),),
    # Review RW1-7: no web search here, and nothing happens on its own.
    "competitive-brief": (
        (
            "**Via web search**:",
            "**From sources the user shares or you can read here** (pages, tickets, "
            "linked files; there is no web search, so say what you could not verify):",
        ),
    ),
    "status-report": (("upcoming milestones automatically", "upcoming milestones"),),
    "policy-lookup": (("and policy documents automatically", "and policy documents"),),
    "code-review": (("Pull the PR diff automatically from", "Pull the PR diff from"),),
    "onboarding": (
        (
            "Create Day 1 calendar events and Week 1 meeting invites automatically",
            "Propose Day 1 calendar events and Week 1 meeting invites for the user to confirm",
        ),
    ),
    "write-query": (
        ("If a data warehouse MCP server is connected:", "If a data warehouse is connected:"),
        ("otherwise Claude will help you find them", "otherwise the agent will help you find them"),
    ),
}
_KEYS = "|".join(re.escape(key) for key in sorted(REPLACEMENTS, key=len, reverse=True))
_PLACEHOLDER = re.compile(rf"(?:\b(your|a|an|the|Your|A|An|The) )?~~({_KEYS})\b")
_CONNECTORS_NOTE = re.compile(
    r"^>?\s*If you see unfamiliar placeholders.*CONNECTORS\.md.*\n\n?", re.M
)
_STANDALONE = re.compile(r"^│ +STANDALONE \(always works\) +│\n", re.M)
_BANNER = re.compile(
    r"^├─+┤\n│ +SUPERCHARGED \(when you connect your tools\) +│\n(?:│ +\+.*\n)*", re.M
)
_USAGE = re.compile(r"^## Usage\n.*?(?=^## |\Z)", re.M | re.S)
NOTICE_HEAD = """\
Skill library of to-herd-cats-ai

The skills in this folder are adapted from knowledge-work-plugins by Anthropic,
{repository},
commit {commit},
licensed under the Apache License, Version 2.0. LICENSE in this folder is that
repository's {license_source} at the same commit. That repository
ships no NOTICE file.

Every file below was modified for to-herd-cats-ai (by backend/scripts/
skill_library_adapt.py): the head reduced to name and description plus licence and
source; the note on CONNECTORS.md and the section on invoking a slash command and its
arguments removed; the parts of a "How It Works" box advertising connected tools
removed; connector placeholders replaced by neutral words; a few sentences that name
a slash command, a local settings file, another assistant, a skill not shipped here,
web search or something done automatically reworded; a closing comment naming the
source, this licence and this notice added. The text is otherwise the source's.

Every SKILL.de.md is a German translation of the shipped SKILL.md beside it, made for
to-herd-cats-ai, with a head and a closing comment that say so.

Files (shipped path, source path at the commit above):
"""


def _placeholder(match: re.Match[str]) -> str:
    article, key = match.group(1), match.group(2)
    words = REPLACEMENTS[key]
    return f"{article} {words}" if article else f"your {words}"


def _title(name: str) -> str:
    if name in TITLES:
        return TITLES[name]
    return " ".join(part.capitalize() for part in name.split("-"))


def _heading(body: str, name: str) -> str:
    pattern = re.compile(rf"^# /{re.escape(name)}(?:\s+-{{1,2}}\s+(.+))?$", re.M)
    body = pattern.sub(lambda m: f"# {m.group(1) or _title(name)}", body, count=1)
    return re.sub(rf"^/{re.escape(name)} ", "", body, flags=re.M)


def adapt(text: str, *, name: str, path: str, commit: str) -> str:
    """The shipped text of one source SKILL.md (the steps of the module docstring)."""
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: no head")
    block, separator, body = text[4:].partition("\n---\n")
    head = yaml.safe_load(block) if separator else None
    if not isinstance(head, dict) or head.get("name") != name:
        raise ValueError(f"{path}: the head does not name {name}")
    meta = {
        "name": name,
        "description": " ".join(str(head["description"]).split()),
        "license": LICENSE_ID,
        "metadata": {"source": REPOSITORY, "commit": commit, "path": path},
    }
    dumped = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10_000)
    body = _CONNECTORS_NOTE.sub("", body)
    body = _USAGE.sub("", body)
    body = _BANNER.sub("", _STANDALONE.sub("", body))
    body = _heading(body, name)
    body = _PLACEHOLDER.sub(_placeholder, body)
    body = re.sub(rf"^User runs `/{re.escape(name)}` or asks", "The user asks", body, flags=re.M)
    for old, new in EDITS.get(name, ()):
        if body.count(old) != 1:
            raise ValueError(f"{path}: the text to reword is not there once: {old[:40]!r}")
        body = body.replace(old, new)
    body = body.rstrip("\n") + "\n"
    comment = (
        f"\n<!-- Source: {REPOSITORY} at commit {commit}, {path}.\n"
        f"     Licensed under the Apache License 2.0 ({HOME}/LICENSE of to-herd-cats-ai);\n"
        f"     modified for to-herd-cats-ai (see {HOME}/NOTICE). -->\n"
    )
    return f"---\n{dumped}---\n{body}{comment}"


def notice(manifest: dict[str, Any]) -> str:
    source = manifest["source"]
    head = NOTICE_HEAD.format(
        repository=source["repository"], commit=source["commit"], license_source=LICENSE_SOURCE
    )
    lines = [head]
    for entry in manifest["skills"]:
        lines.append(f"  skills/{entry['name']}/SKILL.md <- {entry['path']} (modified)\n")
        if "german" in entry:
            german = f"skills/{entry['name']}/SKILL.de.md"
            lines.append(f"  {german} <- {entry['path']} (translated, modified)\n")
    return "".join(lines)


def _head_commit(clone: Path) -> str:
    return (clone / ".git" / "HEAD").read_text(encoding="ascii").strip()


def derive(clone: Path, commit: str) -> tuple[dict[str, Any], dict[Path, str]]:
    """The manifest with fresh hashes and every file to write, by its path."""
    manifest = yaml.safe_load((LIBRARY / "manifest.yaml").read_text(encoding="utf-8"))
    manifest["source"] = {"repository": REPOSITORY, "commit": commit, "license": LICENSE_ID}
    files: dict[Path, str] = {}
    for entry in manifest["skills"]:
        raw = (clone / entry["path"]).read_bytes()
        text = adapt(raw.decode("utf-8"), name=entry["name"], path=entry["path"], commit=commit)
        entry["upstream_sha256"] = hashlib.sha256(raw).hexdigest()
        entry["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        files[LIBRARY / "skills" / entry["name"] / "SKILL.md"] = text
    dumped = yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False, width=10_000)
    files[LIBRARY / "manifest.yaml"] = dumped
    files[LIBRARY / "NOTICE"] = notice(manifest)
    files[LIBRARY / "LICENSE"] = (clone / LICENSE_SOURCE).read_text(encoding="utf-8")
    return manifest, files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="clone", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if _head_commit(args.clone) != args.commit:
        print(f"{args.clone} is not checked out at {args.commit}", file=sys.stderr)
        return 2
    _, files = derive(args.clone, args.commit)
    differing = [
        path
        for path, text in files.items()
        if not path.is_file() or path.read_text(encoding="utf-8") != text
    ]
    if args.check:
        for path in differing:
            print(f"{path.relative_to(LIBRARY).as_posix()}: differs from its derivation")
        return 1 if differing else 0
    for path in differing:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[path], encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
