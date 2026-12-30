"""The shipped skill library holds what its manifest says, under its licence (plan
Schlusspaket Task 5, decisions 11 to 13).

Each test runs one family of checks of `scripts.check_skill_library.problems` on the
library as shipped (nothing found) and on a copy broken on purpose (the check bites).
"""

import shutil
from pathlib import Path

import pytest
import yaml

from app.skill_library import ROOT
from scripts.check_skill_library import problems

FIRST = "competitive-brief"


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    target = tmp_path / "library"
    shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__"))
    return target


def _manifest(root: Path) -> dict:  # type: ignore[type-arg]
    loaded = yaml.safe_load((root / "manifest.yaml").read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _write_manifest(root: Path, manifest: dict) -> None:  # type: ignore[type-arg]
    text = yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False, width=10_000)
    (root / "manifest.yaml").write_text(text, encoding="utf-8")


def _skill(root: Path, name: str = FIRST) -> Path:
    return root / "skills" / name / "SKILL.md"


def _rewrite(root: Path, old: str, new: str, name: str = FIRST) -> None:
    """Change a skill's text and keep its hash right, so only the change is judged."""
    path = _skill(root, name)
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    manifest = _manifest(root)
    from scripts.check_skill_library import sha256_of

    for entry in manifest["skills"]:
        if entry["name"] == name:
            entry["sha256"] = sha256_of(path)
    _write_manifest(root, manifest)


def _found(root: Path, word: str) -> list[str]:
    return [problem for problem in problems(root) if word in problem]


def test_the_shipped_library_has_no_problem() -> None:
    assert problems(ROOT) == []


def test_every_listed_skill_is_a_valid_skill_here(copy: Path) -> None:
    assert _found(ROOT, "invalid") == []
    _rewrite(copy, "\nname: competitive-brief\n", "\nname: Competitive Brief\n")
    assert _found(copy, "invalid skill (name_invalid)")


def test_the_head_keeps_only_name_description_license_and_metadata(copy: Path) -> None:
    _rewrite(copy, "\nlicense: Apache-2.0\n", "\nlicense: Apache-2.0\ncompatibility: any\n")
    assert _found(copy, "head keeps compatibility")


def test_the_name_is_the_folder_and_the_manifest(copy: Path) -> None:
    second = _manifest(copy)["skills"][1]["name"]
    _rewrite(copy, f"\nname: {FIRST}\n", f"\nname: {second}\n")
    assert _found(copy, f"names {second}")


def test_the_hashes_match(copy: Path) -> None:
    assert _found(ROOT, "sha256") == []
    path = _skill(copy)
    path.write_text(path.read_text(encoding="utf-8") + "\nmore\n", encoding="utf-8")
    assert _found(copy, "sha256 differs")
    manifest = _manifest(copy)
    manifest["skills"][0]["upstream_sha256"] = "not a hash"
    _write_manifest(copy, manifest)
    assert _found(copy, "upstream_sha256 invalid")


def test_no_file_is_unlisted_and_none_is_missing(copy: Path) -> None:
    (copy / "skills" / "stray").mkdir()
    (copy / "skills" / "stray" / "SKILL.md").write_text("x", encoding="utf-8")
    (copy / "skills" / FIRST / "notes.md").write_text("x", encoding="utf-8")
    assert _found(copy, "skills/stray: not in the manifest")
    assert _found(copy, f"skills/{FIRST}/notes.md: a side file")
    shutil.rmtree(copy / "skills" / _manifest(copy)["skills"][1]["name"])
    assert _found(copy, "missing")


@pytest.mark.parametrize(
    "added",
    [
        "Ask ~~project tracker.",
        "See CONNECTORS.md.",
        "Read [the guide](references/guide.md).",
        "Review: $ARGUMENTS",
        "Audit: @$1",
        "Run /write-spec next.",
        "Claude will find them.",
        "Use the brand voice from local settings.",
        "│  SUPERCHARGED (when you connect your tools)  │",
        "**Via web search**:",
    ],
)
def test_no_placeholder_or_side_file_is_left(copy: Path, added: str) -> None:
    assert _found(ROOT, "left in the text") == []
    _rewrite(copy, "\n## ", f"\n{added}\n\n## ")
    assert _found(copy, "left in the text")


def test_every_file_says_where_it_comes_from(copy: Path) -> None:
    assert _found(ROOT, "origin") == []
    text = _skill(copy).read_text(encoding="utf-8")
    comment = text[text.rindex("<!--") :]
    _rewrite(copy, comment, comment.replace("modified for to-herd-cats-ai", "copied"))
    assert _found(copy, "origin comment")


def test_the_origin_comment_names_licence_and_notice_by_their_place(copy: Path) -> None:
    # RW1-5: the comment holds wherever the file goes (adopted, exported).
    text = _skill(copy).read_text(encoding="utf-8")
    comment = text[text.rindex("<!--") :]
    assert "backend/app/skill_library/LICENSE" in comment
    assert "backend/app/skill_library/NOTICE" in comment
    moved = comment.replace("backend/app/skill_library/LICENSE", "LICENSE in this folder")
    _rewrite(copy, comment, moved)
    assert _found(copy, "origin comment")


def test_the_head_names_the_source_the_manifest_names(copy: Path) -> None:
    # RW1-4: a head pointing elsewhere is refused even with its hash put right.
    assert _found(ROOT, "head metadata") == []
    entry = _manifest(copy)["skills"][0]
    _rewrite(copy, f"path: {entry['path']}\n", "path: partner-built/slack/skills/x/SKILL.md\n")
    assert _found(copy, "head metadata")


def test_the_notice_names_every_file(copy: Path) -> None:
    notice = copy / "NOTICE"
    entry = _manifest(copy)["skills"][0]
    kept = [line for line in notice.read_text().splitlines() if entry["path"] not in line]
    notice.write_text("\n".join(kept) + "\n", encoding="utf-8")
    assert _found(copy, f"NOTICE does not name {entry['path']}")


def test_the_licence_is_shipped(copy: Path) -> None:
    (copy / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    assert _found(copy, "LICENSE is not the Apache License 2.0")


def test_the_licence_is_exactly_the_terms_of_the_plugin_folders(copy: Path) -> None:
    # RW1-2, RW1-6: its whitespace may change, not a word; no tail after the appendix.
    licence = copy / "LICENSE"
    text = licence.read_text(encoding="utf-8")
    licence.write_text(" ".join(text.split()) + "\n", encoding="utf-8")
    assert _found(copy, "LICENSE") == []
    licence.write_text(text + "\n  Syntax-file, code seperations\n", encoding="utf-8")
    assert _found(copy, "LICENSE is not the Apache License 2.0")


def test_at_most_forty_and_every_category_known(copy: Path) -> None:
    manifest = _manifest(ROOT)
    assert 1 <= len(manifest["skills"]) <= 40
    manifest = _manifest(copy)
    manifest["skills"][0]["category"] = "astrology"
    manifest["skills"].extend(manifest["skills"][:1] * 40)
    _write_manifest(copy, manifest)
    assert _found(copy, "more than 40 skills")
    assert _found(copy, "category astrology unknown")
    assert _found(copy, "listed twice")


def test_no_category_holds_more_than_six(copy: Path) -> None:
    manifest = _manifest(copy)
    for entry in manifest["skills"]:
        entry["category"] = "engineering"
    _write_manifest(copy, manifest)
    assert _found(copy, "more than 6 skills in engineering")


@pytest.mark.parametrize(("field", "limit"), [("title", 80), ("summary", 200)])
def test_titles_and_summaries_in_both_languages(copy: Path, field: str, limit: int) -> None:
    manifest = _manifest(copy)
    manifest["skills"][0][field] = {"de": "x" * (limit + 1)}
    _write_manifest(copy, manifest)
    assert _found(copy, f"{field}.de")
    assert _found(copy, f"{field}.en")


def test_no_partner_folder_is_a_source(copy: Path) -> None:
    manifest = _manifest(copy)
    entry = manifest["skills"][0]
    entry["path"] = f"partner-built/slack/skills/{entry['name']}/SKILL.md"
    _write_manifest(copy, manifest)
    assert _found(copy, "path partner-built/slack")


def test_the_source_is_pinned(copy: Path) -> None:
    manifest = _manifest(copy)
    manifest["source"]["commit"] = "main"
    _write_manifest(copy, manifest)
    assert _found(copy, "source.commit")


def _german(root: Path, name: str = FIRST) -> Path:
    return _skill(root, name).with_name("SKILL.de.md")


def _reword_german(root: Path, old: str, new: str) -> None:
    """Change the German text and keep its hash right, so only the change is judged."""
    from scripts.check_skill_library import sha256_of

    path = _german(root)
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    manifest = _manifest(root)
    entry = next(e for e in manifest["skills"] if e["name"] == FIRST)
    entry["german"]["sha256"] = sha256_of(path)
    _write_manifest(root, manifest)


def test_every_skill_has_a_german_version_with_its_hash(copy: Path) -> None:
    assert _found(ROOT, "SKILL.de.md") == []
    path = _german(copy)
    path.write_text(path.read_text(encoding="utf-8") + "\nmehr\n", encoding="utf-8")
    assert _found(copy, f"skills/{FIRST}/SKILL.de.md: sha256 differs")
    path.unlink()
    assert _found(copy, f"skills/{FIRST}/SKILL.de.md: no German version")


def test_a_translation_of_an_older_english_text_is_refused(copy: Path) -> None:
    _rewrite(copy, "\n## ", "\nA new sentence.\n\n## ")
    assert _found(copy, "not translated from today's English file")


def test_the_german_version_keeps_the_outline(copy: Path) -> None:
    _reword_german(copy, "\n## ", "\n## Ein Abschnitt mehr\n\n## ")
    assert _found(copy, f"skills/{FIRST}/SKILL.de.md: ")


def test_the_german_version_says_that_it_is_a_translation(copy: Path) -> None:
    text = _german(copy).read_text(encoding="utf-8")
    comment = text[text.rindex("<!--") :]
    _reword_german(copy, comment, comment.replace("translated into German", "copied"))
    assert _found(copy, f"skills/{FIRST}/SKILL.de.md: no origin comment")
    _reword_german(copy, "language: de\n", "language: en\n")
    assert _found(copy, f"skills/{FIRST}/SKILL.de.md: head metadata")


def test_the_notice_names_every_translation(copy: Path) -> None:
    notice = copy / "NOTICE"
    kept = [li for li in notice.read_text().splitlines() if f"{FIRST}/SKILL.de.md" not in li]
    notice.write_text("\n".join(kept) + "\n", encoding="utf-8")
    assert _found(copy, f"NOTICE does not name skills/{FIRST}/SKILL.de.md")


def test_the_project_notice_names_the_library_and_its_commit() -> None:
    notice = (ROOT.parents[2] / "NOTICE").read_text(encoding="utf-8")
    source = _manifest(ROOT)["source"]
    assert source["repository"] in notice
    assert source["commit"] in notice
    assert "backend/app/skill_library/NOTICE" in notice
