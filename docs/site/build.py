"""Builds the documentation website (GitHub Pages) from the repository's Markdown, in
English at `/` and German at `/de/` (plan 2026-12-18-zweisprachige-doku, decision 10).

Only for building the site, never part of the app: run with the pinned tools of
`docs/site/requirements.txt`,

    python docs/site/build.py --out _site

Each language gets a tree of its own under `--work` (default: a temporary folder):
the pages under English slugs in both languages (so the theme's language selector
stays on the page), the tour's pictures and the architecture diagrams. Links between
pages of one language become links between their slugs, links to the other language
become links into the other site, and links to anything else in the repository
(code, the German-only notes, the demos) become addresses on GitHub. Then MkDocs with
the Material theme builds the English site into `--out` and the German one into
`--out/de`.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from posixpath import normpath

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "janschachtschabel/to-herd-cats-ai-harness")
SITE_URL = os.environ.get(
    "HERD_SITE_URL", f"https://{REPOSITORY.split('/')[0]}.github.io/{REPOSITORY.split('/')[1]}/"
)
BRANCH = os.environ.get("HERD_SITE_BRANCH", "main")


@dataclass(frozen=True)
class Page:
    slug: str  # the page's name in both sites ("index" is the start page)
    en: str  # the English source, from the repository's root
    de: str  # the German source
    nav: str = ""  # "English|Deutsch" in the menu, where the title would mislead


# Every page of the site, by section; `tests/test_doc_site.py` holds the list to the
# document pairs of `tests/test_doc_languages.PAIRS`.
SECTIONS: dict[str, tuple[str, list[Page]]] = {
    "start": (
        "Getting started|Erste Schritte",
        [
            Page("index", "README.md", "README.de.md", "Overview|Übersicht"),
            Page(
                "at-a-glance",
                "docs/FEATURES.md",
                "docs/de/FUNKTIONEN.md",
                "At a glance|Auf einen Blick",
            ),
            Page("installation", "docs/INSTALLATION.md", "docs/de/INSTALLATION.md"),
            Page("docker-server", "docs/DOCKER-SERVER.md", "docs/de/DOCKER-SERVER.md"),
            Page(
                "helm",
                "deploy/helm/to-herd-cats-ai/README.md",
                "deploy/helm/to-herd-cats-ai/README.de.md",
            ),
            Page("usage", "docs/USAGE.md", "docs/de/BENUTZUNG.md", "User guide|Anleitung"),
            Page("tour", "docs/TOUR.md", "docs/de/RUNDGANG.md"),
        ],
    ),
    "app": (
        "Using the app|Die App benutzen",
        [
            Page("wiki", "docs/WIKI.md", "docs/de/WIKI.md"),
            Page("obsidian", "docs/OBSIDIAN.md", "docs/de/OBSIDIAN.md"),
            Page("okf", "docs/OKF.md", "docs/de/OKF.md"),
            Page("wiki-care", "docs/WIKI-CARE.md", "docs/de/WIKI-PFLEGE.md"),
            Page("messaging", "docs/MESSAGING.md", "docs/de/NACHRICHTEN.md"),
            Page("tickets", "docs/TICKETS.md", "docs/de/TICKETS.md"),
            Page("whiteboards", "docs/WHITEBOARDS.md", "docs/de/WHITEBOARDS.md"),
            Page("calendar", "docs/CALENDAR.md", "docs/de/KALENDER.md"),
            Page("drive", "docs/DRIVE.md", "docs/de/DRIVE.md"),
            Page("mail", "docs/MAIL.md", "docs/de/MAIL.md"),
            Page("ai", "docs/AI.md", "docs/de/KI.md"),
            Page("chat", "docs/CHAT.md", "docs/de/CHAT.md"),
            Page("ai-agents", "docs/AI-AGENTS.md", "docs/de/AGENTEN.md"),
            Page("mcp", "docs/MCP.md", "docs/de/MCP.md"),
        ],
    ),
    "run": (
        "Operations|Betrieb",
        [
            Page(
                "administration",
                "docs/ADMINISTRATION.md",
                "docs/de/VERWALTUNG.md",
                "Setting up for a team|Für ein Team einrichten",
            ),
            Page("sign-in", "docs/SIGN-IN.md", "docs/de/ANMELDUNG.md"),
            Page("google", "docs/GOOGLE.md", "docs/de/GOOGLE.md", "Setting up Google|Google einrichten"),
            Page("configuration", "docs/CONFIGURATION.md", "docs/de/KONFIGURATION.md"),
            Page("operations", "docs/OPERATIONS.md", "docs/de/BETRIEB.md"),
            Page("backup", "docs/BACKUP.md", "docs/de/SICHERUNG.md"),
            Page("security", "docs/SECURITY.md", "docs/de/SICHERHEIT.md"),
            Page("architecture", "docs/architecture/README.md", "docs/de/architektur/README.md"),
            Page("development", "docs/DEVELOPMENT.md", "docs/de/ENTWICKLUNG.md"),
        ],
    ),
}
PAGES = [page for _, pages in SECTIONS.values() for page in pages]
LANGS = ("en", "de")
# Folders copied whole into both trees, so pictures keep their place.
ASSETS = ("docs/images", "docs/architecture")
ASSET_SUFFIXES = {".png", ".svg", ".webp"}

LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^()\s]+)((?:\s+\"[^\"]*\")?)\)")
FENCE = re.compile(r"^\s*(```|~~~)")


def _sources(lang: str) -> dict[str, Page]:
    return {getattr(page, lang): page for page in PAGES}


def _page_url(slug: str) -> str:
    """A page's place within its site, as MkDocs writes it (directory addresses)."""
    return "" if slug == "index" else f"{slug}/"


def _cross(page: Page, lang: str, target: Page, anchor: str) -> str:
    """From `page` in `lang` to `target` in the other language's site, relative to the
    address MkDocs serves `page` at (it leaves such links as written)."""
    here = ("de/" if lang == "de" else "") + _page_url(page.slug)
    there = ("" if lang == "de" else "de/") + _page_url(target.slug)
    return ("../" * here.count("/") + there or "./") + anchor


def rewrite_link(page: Page, lang: str, target: str) -> str:
    """The address `target`, written in `page`'s source of `lang`, as the site needs it."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
        return target
    path, _, anchor = target.partition("#")
    anchor = f"#{anchor}" if anchor else ""
    source = getattr(page, lang)
    resolved = normpath(str(Path(source).parent / path)) if path else source
    if resolved.startswith("../"):
        return target
    own, other = _sources(lang), _sources("de" if lang == "en" else "en")
    if resolved in own:
        return f"{own[resolved].slug}.md{anchor}"
    if resolved in other:
        return _cross(page, lang, other[resolved], anchor)
    if any(resolved.startswith(f"{folder}/") for folder in ASSETS):
        return resolved.removeprefix("docs/") + anchor
    kind = "tree" if (ROOT / resolved).is_dir() else "blob"
    return f"https://github.com/{REPOSITORY}/{kind}/{BRANCH}/{resolved}{anchor}"


def rewrite(page: Page, lang: str, text: str) -> str:
    """Every inline link and picture of `text` outside fenced code, rewritten (a link's
    text may run over several lines)."""
    out: list[str] = []
    prose: list[str] = []
    fenced = None

    def flush() -> None:
        out.append(
            LINK.sub(
                lambda m: (
                    f"{m.group(1)}[{m.group(2)}]"
                    f"({rewrite_link(page, lang, m.group(3))}{m.group(4)})"
                ),
                "".join(prose),
            )
        )
        prose.clear()

    for line in text.splitlines(keepends=True):
        mark = FENCE.match(line)
        if mark:
            flush()
            fenced = None if fenced == mark.group(1) else (fenced or mark.group(1))
            out.append(line)
        elif fenced:
            out.append(line)
        else:
            prose.append(line)
    flush()
    return "".join(out)


def title_of(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    raise ValueError("a page without a title")


def _yaml_text(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def config(lang: str, titles: dict[str, str], docs_dir: Path) -> str:
    """The language's `mkdocs.yml`."""
    index = 0 if lang == "en" else 1
    nav: list[str] = []
    for name, pages in SECTIONS.values():
        nav.append(f"  - {_yaml_text(name.split('|')[index])}:")
        for page in pages:
            title = page.nav.split("|")[index] if page.nav else titles[page.slug]
            nav.append(f"      - {_yaml_text(title)}: {page.slug}.md")
    site_url = SITE_URL if lang == "en" else f"{SITE_URL}de/"
    return "\n".join(
        [
            "site_name: To Herd Cats",
            f"site_url: {_yaml_text(site_url)}",
            f"repo_url: {_yaml_text(f'https://github.com/{REPOSITORY}')}",
            f"docs_dir: {_yaml_text(str(docs_dir))}",
            "use_directory_urls: true",
            "theme:",
            "  name: material",
            f"  language: {lang}",
            "  font: false",
            "  features:",
            "    - navigation.sections",
            "    - navigation.top",
            "    - search.highlight",
            "    - content.code.copy",
            "  palette:",
            "    - media: '(prefers-color-scheme: light)'",
            "      scheme: default",
            "      toggle: {icon: material/weather-night, name: Dark}",
            "    - media: '(prefers-color-scheme: dark)'",
            "      scheme: slate",
            "      toggle: {icon: material/weather-sunny, name: Light}",
            "plugins:",
            "  - search",
            "markdown_extensions:",
            "  - tables",
            "  - admonition",
            "  - attr_list",
            "  - pymdownx.superfences",
            "  - toc:",
            "      permalink: true",
            "      slugify: !!python/object/apply:pymdownx.slugs.slugify",
            "        kwds:",
            "          case: lower",
            "extra:",
            "  alternate:",
            f"    - {{name: English, link: {_yaml_text(SITE_URL)}, lang: en}}",
            f"    - {{name: Deutsch, link: {_yaml_text(SITE_URL + 'de/')}, lang: de}}",
            "validation:",
            "  links:",
            "    unrecognized_links: ignore",
            "nav:",
            *nav,
            "",
        ]
    )


def _ours(file: Path, lang: str) -> bool:
    """False for the other language's tour pictures (each site carries its own)."""
    parts = file.relative_to(ROOT / "docs").parts
    return not (parts[:2] == ("images", "tour") and len(parts) > 2 and parts[2] != lang)


def tree(lang: str, work: Path) -> Path:
    """Writes the language's pages, pictures and `mkdocs.yml` into `work/lang`; the
    path of its `mkdocs.yml`."""
    base = work / lang
    docs = base / "docs"
    docs.mkdir(parents=True)
    for folder in ASSETS:
        for file in sorted((ROOT / folder).rglob("*")):
            if file.is_file() and file.suffix in ASSET_SUFFIXES and _ours(file, lang):
                target = docs / file.relative_to(ROOT / "docs")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
    titles: dict[str, str] = {}
    for page in PAGES:
        text = (ROOT / getattr(page, lang)).read_text(encoding="utf-8")
        titles[page.slug] = title_of(text)
        (docs / f"{page.slug}.md").write_text(rewrite(page, lang, text), encoding="utf-8")
    path = base / "mkdocs.yml"
    path.write_text(config(lang, titles, docs), encoding="utf-8")
    return path


def build(out: Path, work: Path) -> None:
    for lang in LANGS:
        site = out if lang == "en" else out / "de"
        command = [sys.executable, "-m", "mkdocs", "build", "-q", "-f", str(tree(lang, work))]
        quiet = {**os.environ, "NO_MKDOCS_2_WARNING": "1"}
        subprocess.run([*command, "-d", str(site)], check=True, env=quiet)  # noqa: S603 (our own interpreter and paths)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="where the site goes")
    parser.add_argument("--work", type=Path, help="where the trees go (default: temporary)")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    if args.work:
        work = args.work.resolve()
        shutil.rmtree(work, ignore_errors=True)
        build(out, work)
    else:
        with tempfile.TemporaryDirectory() as folder:
            build(out, Path(folder))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
